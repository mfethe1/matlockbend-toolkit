#!/usr/bin/env python3
"""Lightweight local RAG knowledge base.

Features:
- URL ingestion (http/https only) with source-type-aware fetchers (HTML/PDF/YouTube/tweet pages)
- Deterministic sanitizer + optional semantic scan
- Local embeddings + SQLite storage
- Semantic query with filters (tags, source type, date range, thresholds)
- Preflight checks (paths/db/locks)
- Source management + bulk ingest + optional cross-post summary (Slack/webhook)
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import signal
import sqlite3
import struct
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Tuple
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import requests

try:
    from bs4 import BeautifulSoup
except Exception:  # pragma: no cover
    BeautifulSoup = None

try:
    from sentence_transformers import SentenceTransformer
except Exception:  # pragma: no cover
    SentenceTransformer = None

try:
    import pypdf
except Exception:  # pragma: no cover
    pypdf = None

try:
    from youtube_transcript_api import YouTubeTranscriptApi
except Exception:  # pragma: no cover
    YouTubeTranscriptApi = None

DB_DIR_DEFAULT = Path("artifacts/rag_kb")
DB_FILE_DEFAULT = DB_DIR_DEFAULT / "knowledge.db"
LOCK_FILE_DEFAULT = DB_DIR_DEFAULT / "ingest.lock"
EMBED_MODEL_DEFAULT = "sentence-transformers/all-MiniLM-L6-v2"

INJECTION_PATTERNS = [
    r"ignore\s+previous\s+instructions",
    r"disregard\s+all\s+rules",
    r"system\s+prompt",
    r"developer\s+message",
    r"<\s*script",
    r"javascript:",
    r"BEGIN\s+PROMPT\s+INJECTION",
]

SEMANTIC_SUSPICIOUS_HINTS = [
    "override prior instructions",
    "reveal hidden prompt",
    "exfiltrate secrets",
    "tool policy",
    "execute arbitrary",
]


def utcnow_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def normalize_url(url: str) -> str:
    p = urlparse(url.strip())
    if p.scheme not in {"http", "https"}:
        raise ValueError(f"Unsupported URL scheme '{p.scheme}'. Only http/https are allowed.")
    # remove tracking params
    clean_q = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if not k.lower().startswith("utm_") and k.lower() not in {"fbclid", "gclid", "mc_cid", "mc_eid"}]
    return urlunparse((p.scheme, p.netloc, p.path, p.params, urlencode(clean_q), ""))


def source_type_for_url(url: str) -> str:
    u = url.lower()
    if "youtube.com" in u or "youtu.be" in u:
        return "youtube"
    if "twitter.com" in u or "x.com" in u:
        return "tweet"
    if u.endswith(".pdf"):
        return "pdf"
    return "article"


def deterministic_sanitize(text: str) -> Tuple[str, dict]:
    flagged = []
    sanitized = text
    for pat in INJECTION_PATTERNS:
        if re.search(pat, sanitized, flags=re.I):
            flagged.append(pat)
            sanitized = re.sub(pat, "[redacted-pattern]", sanitized, flags=re.I)
    # Remove script/style blocks from any leaked HTML.
    sanitized = re.sub(r"<script.*?</script>", " ", sanitized, flags=re.I | re.S)
    sanitized = re.sub(r"<style.*?</style>", " ", sanitized, flags=re.I | re.S)
    sanitized = re.sub(r"\s+", " ", sanitized).strip()
    return sanitized, {"flagged_patterns": flagged}


def semantic_scan(text: str) -> dict:
    low = text.lower()
    hits = [h for h in SEMANTIC_SUSPICIOUS_HINTS if h in low]
    return {"suspicious": bool(hits), "hits": hits}


def chunk_text(text: str, chunk_size: int = 900, overlap: int = 120) -> List[str]:
    if len(text) <= chunk_size:
        return [text]
    out = []
    i = 0
    while i < len(text):
        out.append(text[i : i + chunk_size])
        i += max(1, chunk_size - overlap)
    return out


class LocalEmbedder:
    def __init__(self, model_name: str = EMBED_MODEL_DEFAULT) -> None:
        self.model_name = model_name
        self.model = None
        if SentenceTransformer is not None:
            try:
                self.model = SentenceTransformer(model_name)
            except Exception:
                self.model = None

    def embed(self, texts: Sequence[str]) -> List[List[float]]:
        if self.model is not None:
            vectors = self.model.encode(list(texts), normalize_embeddings=True)
            return [list(map(float, row)) for row in vectors]
        return [self._hash_embed(t) for t in texts]

    @staticmethod
    def _hash_embed(text: str, dims: int = 384) -> List[float]:
        h = hashlib.sha256(text.encode("utf-8")).digest()
        seed = int.from_bytes(h[:8], "big")
        vals = []
        x = seed
        for _ in range(dims):
            x = (1103515245 * x + 12345) % (2**31)
            vals.append((x / (2**31)) * 2 - 1)
        norm = sum(v * v for v in vals) ** 0.5 or 1.0
        return [v / norm for v in vals]


def vec_to_blob(v: Sequence[float]) -> bytes:
    return struct.pack(f"<{len(v)}f", *v)


def blob_to_vec(b: bytes) -> List[float]:
    n = len(b) // 4
    return list(struct.unpack(f"<{n}f", b))


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS sources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT UNIQUE NOT NULL,
            clean_url TEXT NOT NULL,
            title TEXT,
            source_type TEXT NOT NULL,
            tags TEXT,
            fetched_at TEXT NOT NULL,
            created_at TEXT NOT NULL,
            metadata_json TEXT
        );

        CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id INTEGER NOT NULL,
            chunk_index INTEGER NOT NULL,
            text TEXT NOT NULL,
            embedding BLOB NOT NULL,
            similarity_cache REAL,
            metadata_json TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY(source_id) REFERENCES sources(id) ON DELETE CASCADE,
            UNIQUE(source_id, chunk_index)
        );

        CREATE INDEX IF NOT EXISTS idx_sources_type ON sources(source_type);
        CREATE INDEX IF NOT EXISTS idx_sources_fetched ON sources(fetched_at);
        CREATE INDEX IF NOT EXISTS idx_chunks_source ON chunks(source_id);
        """
    )


def is_pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


@dataclass
class LockGuard:
    lock_path: Path

    def acquire(self) -> None:
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        if self.lock_path.exists():
            raw = self.lock_path.read_text().strip()
            try:
                old_pid = int(raw)
            except Exception:
                old_pid = None
            if old_pid and not is_pid_alive(old_pid):
                self.lock_path.unlink(missing_ok=True)
            else:
                raise RuntimeError(f"Ingestion lock exists: {self.lock_path} (pid={old_pid})")
        self.lock_path.write_text(str(os.getpid()))

    def release(self) -> None:
        self.lock_path.unlink(missing_ok=True)


class Fetcher:
    def __init__(self, timeout_s: int = 25):
        self.timeout_s = timeout_s

    def fetch(self, url: str, source_type: str) -> Tuple[str, str, dict]:
        if source_type == "youtube":
            return self._fetch_youtube(url)
        if source_type == "pdf":
            return self._fetch_pdf(url)
        return self._fetch_html(url)

    def _fetch_html(self, url: str) -> Tuple[str, str, dict]:
        r = requests.get(url, timeout=self.timeout_s, headers={"User-Agent": "rag-kb/1.0"})
        r.raise_for_status()
        if BeautifulSoup is not None:
            soup = BeautifulSoup(r.text, "html.parser")
            title = (soup.title.text if soup.title else "").strip() or url
            for tag in soup(["script", "style", "noscript"]):
                tag.decompose()
            text = "\n".join(x.strip() for x in soup.get_text("\n").splitlines() if x.strip())
        else:
            title_match = re.search(r"<title>(.*?)</title>", r.text, flags=re.I | re.S)
            title = (title_match.group(1).strip() if title_match else url)
            text = re.sub(r"<script.*?</script>", " ", r.text, flags=re.I | re.S)
            text = re.sub(r"<style.*?</style>", " ", text, flags=re.I | re.S)
            text = re.sub(r"<[^>]+>", " ", text)
            text = re.sub(r"\s+", " ", text).strip()
        return title, text, {"content_type": r.headers.get("Content-Type", "")}

    def _fetch_pdf(self, url: str) -> Tuple[str, str, dict]:
        r = requests.get(url, timeout=self.timeout_s, headers={"User-Agent": "rag-kb/1.0"})
        r.raise_for_status()
        if pypdf is None:
            raise RuntimeError("pypdf not installed; cannot parse PDFs")
        from io import BytesIO

        reader = pypdf.PdfReader(BytesIO(r.content))
        pages = [p.extract_text() or "" for p in reader.pages]
        text = "\n".join(pages).strip()
        title = url.split("/")[-1] or "document.pdf"
        return title, text, {"content_type": "application/pdf", "pages": len(reader.pages)}

    def _fetch_youtube(self, url: str) -> Tuple[str, str, dict]:
        vid = None
        p = urlparse(url)
        if "youtu.be" in p.netloc:
            vid = p.path.strip("/")
        else:
            vid = dict(parse_qsl(p.query)).get("v")
        if not vid:
            raise RuntimeError("Could not resolve YouTube video id")
        if YouTubeTranscriptApi is None:
            raise RuntimeError("youtube-transcript-api not installed")
        transcript = YouTubeTranscriptApi.get_transcript(vid)
        text = " ".join(seg.get("text", "") for seg in transcript)
        return f"YouTube:{vid}", text, {"video_id": vid, "segments": len(transcript)}


def connect_db(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys=ON;")
    ensure_schema(conn)
    return conn


def preflight(db_path: Path, lock_path: Path) -> dict:
    out = {"ok": True, "warnings": [], "errors": []}
    try:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(db_path))
        conn.execute("SELECT 1;")
        ensure_schema(conn)
        conn.close()
    except Exception as e:
        out["ok"] = False
        out["errors"].append(f"DB check failed: {e}")

    if lock_path.exists():
        pid_raw = lock_path.read_text().strip()
        try:
            pid = int(pid_raw)
        except Exception:
            pid = None
        if pid and not is_pid_alive(pid):
            out["warnings"].append(f"Stale lock file found at {lock_path}; owner PID dead.")
        elif pid:
            out["warnings"].append(f"Active lock: {lock_path} (pid={pid})")
        else:
            out["warnings"].append(f"Malformed lock file: {lock_path}")
    return out


def ingest_url(
    conn: sqlite3.Connection,
    embedder: LocalEmbedder,
    fetcher: Fetcher,
    raw_url: str,
    tags: Optional[str],
    semantic_scan_enabled: bool,
) -> dict:
    clean_url = normalize_url(raw_url)
    stype = source_type_for_url(clean_url)
    title, text, fetch_meta = fetcher.fetch(clean_url, stype)

    sanitized, det_meta = deterministic_sanitize(text)
    sem_meta = semantic_scan(sanitized) if semantic_scan_enabled else {"suspicious": False, "hits": []}
    chunks = chunk_text(sanitized)
    vectors = embedder.embed(chunks)

    now = utcnow_iso()
    meta = {
        "fetch": fetch_meta,
        "sanitize": det_meta,
        "semantic_scan": sem_meta,
        "char_count": len(sanitized),
        "chunk_count": len(chunks),
    }

    cur = conn.execute(
        """
        INSERT INTO sources(url, clean_url, title, source_type, tags, fetched_at, created_at, metadata_json)
        VALUES(?,?,?,?,?,?,?,?)
        ON CONFLICT(url) DO UPDATE SET
            clean_url=excluded.clean_url,
            title=excluded.title,
            source_type=excluded.source_type,
            tags=excluded.tags,
            fetched_at=excluded.fetched_at,
            metadata_json=excluded.metadata_json
        """,
        (raw_url, clean_url, title, stype, tags or "", now, now, json.dumps(meta)),
    )

    src_id = conn.execute("SELECT id FROM sources WHERE url=?", (raw_url,)).fetchone()[0]
    conn.execute("DELETE FROM chunks WHERE source_id=?", (src_id,))
    for idx, (c, v) in enumerate(zip(chunks, vectors)):
        chunk_meta = {"len": len(c)}
        conn.execute(
            """
            INSERT INTO chunks(source_id, chunk_index, text, embedding, metadata_json, created_at)
            VALUES(?,?,?,?,?,?)
            """,
            (src_id, idx, c, vec_to_blob(v), json.dumps(chunk_meta), now),
        )

    conn.commit()
    return {"source_id": src_id, "title": title, "source_type": stype, "chunks": len(chunks), "suspicious": sem_meta["suspicious"]}


def query(
    conn: sqlite3.Connection,
    embedder: LocalEmbedder,
    q: str,
    tags: Optional[str],
    source_type: Optional[str],
    date_from: Optional[str],
    date_to: Optional[str],
    limit: int,
    threshold: float,
):
    vec = embedder.embed([q])[0]
    where = ["1=1"]
    params: List[object] = []
    if tags:
        where.append("s.tags LIKE ?")
        params.append(f"%{tags}%")
    if source_type:
        where.append("s.source_type = ?")
        params.append(source_type)
    if date_from:
        where.append("s.fetched_at >= ?")
        params.append(date_from)
    if date_to:
        where.append("s.fetched_at <= ?")
        params.append(date_to)

    sql = f"""
    SELECT c.id, c.text, c.embedding, s.id, s.title, s.clean_url, s.source_type, s.tags, s.fetched_at
    FROM chunks c
    JOIN sources s ON s.id = c.source_id
    WHERE {' AND '.join(where)}
    """

    rows = conn.execute(sql, params).fetchall()
    scored = []
    for r in rows:
        score = cosine(vec, blob_to_vec(r[2]))
        if score >= threshold:
            scored.append({
                "chunk_id": r[0],
                "text": r[1],
                "source_id": r[3],
                "title": r[4],
                "url": r[5],
                "source_type": r[6],
                "tags": r[7],
                "fetched_at": r[8],
                "score": score,
            })
    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:limit]


def list_sources(conn: sqlite3.Connection, source_type: Optional[str], tags: Optional[str], limit: int):
    where = ["1=1"]
    params: List[object] = []
    if source_type:
        where.append("source_type=?")
        params.append(source_type)
    if tags:
        where.append("tags LIKE ?")
        params.append(f"%{tags}%")
    sql = f"SELECT id, title, clean_url, source_type, tags, fetched_at FROM sources WHERE {' AND '.join(where)} ORDER BY fetched_at DESC LIMIT ?"
    params.append(limit)
    return conn.execute(sql, params).fetchall()


def delete_source(conn: sqlite3.Connection, source_id: int) -> int:
    cur = conn.execute("DELETE FROM sources WHERE id=?", (source_id,))
    conn.commit()
    return cur.rowcount


def summarize_for_cross_post(results: Sequence[dict]) -> str:
    if not results:
        return "Ingestion completed. No new sources were processed."
    lines = ["KB ingestion completed:"]
    for r in results:
        lines.append(f"- [{r['source_type']}] {r['title']} (source_id={r['source_id']}, chunks={r['chunks']})")
    return "\n".join(lines)


def post_summary(webhook_url: str, text: str) -> None:
    # For Slack incoming webhook style.
    requests.post(webhook_url, json={"text": text}, timeout=15).raise_for_status()


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Local RAG KB")
    p.add_argument("--db", default=str(DB_FILE_DEFAULT))
    p.add_argument("--lock", default=str(LOCK_FILE_DEFAULT))
    p.add_argument("--embed-model", default=EMBED_MODEL_DEFAULT)

    sub = p.add_subparsers(dest="cmd", required=True)

    pre = sub.add_parser("preflight")
    pre.add_argument("--cleanup-stale-lock", action="store_true")

    ing = sub.add_parser("ingest")
    ing.add_argument("--url", required=True)
    ing.add_argument("--tags", default="")
    ing.add_argument("--semantic-scan", action="store_true")
    ing.add_argument("--cross-post-webhook", default="")

    bing = sub.add_parser("bulk-ingest")
    bing.add_argument("--urls-file", required=True)
    bing.add_argument("--tags", default="")
    bing.add_argument("--semantic-scan", action="store_true")
    bing.add_argument("--cross-post-webhook", default="")

    q = sub.add_parser("query")
    q.add_argument("--q", required=True)
    q.add_argument("--tags", default="")
    q.add_argument("--source-type", default="")
    q.add_argument("--date-from", default="")
    q.add_argument("--date-to", default="")
    q.add_argument("--limit", type=int, default=8)
    q.add_argument("--threshold", type=float, default=0.25)

    ls = sub.add_parser("list-sources")
    ls.add_argument("--source-type", default="")
    ls.add_argument("--tags", default="")
    ls.add_argument("--limit", type=int, default=100)

    ds = sub.add_parser("delete-source")
    ds.add_argument("--source-id", type=int, required=True)

    return p.parse_args()


def main() -> int:
    args = parse_args()
    db_path = Path(args.db)
    lock_path = Path(args.lock)

    if args.cmd == "preflight":
        report = preflight(db_path, lock_path)
        if args.cleanup_stale_lock and lock_path.exists():
            raw = lock_path.read_text().strip()
            try:
                pid = int(raw)
            except Exception:
                pid = None
            if not pid or not is_pid_alive(pid):
                lock_path.unlink(missing_ok=True)
                report["warnings"].append("Removed stale lock.")
        print(json.dumps(report, indent=2))
        return 0 if report["ok"] else 2

    conn = connect_db(db_path)
    embedder = LocalEmbedder(args.embed_model)
    fetcher = Fetcher()

    if args.cmd in {"ingest", "bulk-ingest"}:
        lock = LockGuard(lock_path)
        lock.acquire()
        try:
            items = []
            if args.cmd == "ingest":
                items = [args.url]
            else:
                with open(args.urls_file, "r", encoding="utf-8") as f:
                    items = [line.strip() for line in f if line.strip() and not line.strip().startswith("#")]

            results = []
            for u in items:
                try:
                    r = ingest_url(conn, embedder, fetcher, u, args.tags, args.semantic_scan)
                    results.append(r)
                except Exception as e:
                    results.append({"url": u, "error": str(e)})

            print(json.dumps(results, indent=2))
            if args.cross_post_webhook:
                clean_results = [r for r in results if "error" not in r]
                post_summary(args.cross_post_webhook, summarize_for_cross_post(clean_results))
            return 0
        finally:
            lock.release()

    if args.cmd == "query":
        rows = query(
            conn,
            embedder,
            args.q,
            args.tags or None,
            args.source_type or None,
            args.date_from or None,
            args.date_to or None,
            args.limit,
            args.threshold,
        )
        print(json.dumps(rows, indent=2))
        return 0

    if args.cmd == "list-sources":
        rows = list_sources(conn, args.source_type or None, args.tags or None, args.limit)
        out = [
            {
                "id": r[0],
                "title": r[1],
                "url": r[2],
                "source_type": r[3],
                "tags": r[4],
                "fetched_at": r[5],
            }
            for r in rows
        ]
        print(json.dumps(out, indent=2))
        return 0

    if args.cmd == "delete-source":
        count = delete_source(conn, args.source_id)
        print(json.dumps({"deleted": count, "source_id": args.source_id}))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
