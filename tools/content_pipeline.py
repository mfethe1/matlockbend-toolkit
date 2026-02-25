#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sqlite3
import struct
from pathlib import Path
from typing import List, Sequence

import requests

BASE = Path("artifacts/content_pipeline")
IDEAS_DB = BASE / "ideas.db"
CARDS_DIR = BASE / "cards"
RAG_DB = Path("artifacts/rag_kb/knowledge.db")


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def hash_embed(text: str, dims: int = 384) -> List[float]:
    h = hashlib.sha256(text.encode("utf-8")).digest()
    x = int.from_bytes(h[:8], "big")
    vals = []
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


def connect_ideas() -> sqlite3.Connection:
    BASE.mkdir(parents=True, exist_ok=True)
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(IDEAS_DB))
    conn.execute("PRAGMA foreign_keys=ON;")
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS ideas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic TEXT NOT NULL,
            summary TEXT,
            sources_json TEXT,
            outline_json TEXT,
            status TEXT NOT NULL, -- proposed|accepted|rejected|produced|duplicate
            duplicate_of INTEGER,
            similarity REAL,
            embedding BLOB NOT NULL,
            thread_id TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS cards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            idea_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            body TEXT NOT NULL,
            tool_name TEXT NOT NULL,
            external_id TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY(idea_id) REFERENCES ideas(id) ON DELETE CASCADE
        );

        CREATE INDEX IF NOT EXISTS idx_ideas_status ON ideas(status);
        """
    )
    return conn


def preflight() -> dict:
    out = {"ok": True, "errors": [], "warnings": []}
    try:
        connect_ideas().close()
    except Exception as e:
        out["ok"] = False
        out["errors"].append(f"ideas db failed: {e}")
    if not RAG_DB.exists():
        out["warnings"].append(f"RAG db missing: {RAG_DB}")
    return out


def search_kb(topic: str, limit: int = 5) -> List[dict]:
    if not RAG_DB.exists():
        return []
    v = hash_embed(topic)
    conn = sqlite3.connect(str(RAG_DB))
    rows = conn.execute(
        """
        SELECT c.text, c.embedding, s.title, s.clean_url, s.source_type, s.tags, s.fetched_at
        FROM chunks c JOIN sources s ON s.id = c.source_id
        """
    ).fetchall()
    scored = []
    for text, emb, title, url, stype, tags, fetched in rows:
        score = cosine(v, blob_to_vec(emb))
        scored.append(
            {
                "title": title,
                "url": url,
                "source_type": stype,
                "tags": tags,
                "fetched_at": fetched,
                "snippet": (text or "")[:220],
                "score": score,
            }
        )
    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:limit]


def search_social(topic: str, limit: int = 8) -> List[dict]:
    out: List[dict] = []
    # Reddit (no key)
    try:
        rr = requests.get(
            "https://www.reddit.com/search.json",
            params={"q": topic, "sort": "relevance", "limit": limit},
            headers={"User-Agent": "content-pipeline/1.0"},
            timeout=12,
        )
        rr.raise_for_status()
        for child in rr.json().get("data", {}).get("children", []):
            d = child.get("data", {})
            out.append(
                {
                    "platform": "reddit",
                    "title": d.get("title", ""),
                    "url": "https://reddit.com" + d.get("permalink", ""),
                    "score_hint": d.get("score", 0),
                }
            )
    except Exception:
        pass

    # HackerNews/Algolia (broader discourse)
    try:
        hr = requests.get(
            "https://hn.algolia.com/api/v1/search",
            params={"query": topic, "hitsPerPage": limit},
            timeout=12,
        )
        hr.raise_for_status()
        for hit in hr.json().get("hits", []):
            out.append(
                {
                    "platform": "hackernews",
                    "title": hit.get("title") or hit.get("story_title") or "",
                    "url": hit.get("url") or hit.get("story_url") or "",
                    "score_hint": hit.get("points", 0),
                }
            )
    except Exception:
        pass

    return out[: limit * 2]


def _token_jaccard(a: str, b: str) -> float:
    ta = {t for t in re.findall(r"[a-z0-9]+", a.lower()) if len(t) > 2}
    tb = {t for t in re.findall(r"[a-z0-9]+", b.lower()) if len(t) > 2}
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def find_duplicate_gate(conn: sqlite3.Connection, topic: str, threshold: float) -> dict:
    v = hash_embed(topic)
    rows = conn.execute("SELECT id, topic, embedding, status FROM ideas").fetchall()
    best = {"similarity": -1.0}
    for iid, itopic, emb, status in rows:
        vec_sim = cosine(v, blob_to_vec(emb))
        tok_sim = _token_jaccard(topic, itopic)
        sim = max(vec_sim, tok_sim)
        if sim > best["similarity"]:
            best = {"idea_id": iid, "topic": itopic, "status": status, "similarity": sim}
    blocked = best.get("similarity", -1.0) >= threshold
    return {"blocked": blocked, **best}


def build_outline(topic: str) -> List[str]:
    return [
        f"Hook: Why {topic} matters right now",
        "Context: key pain points + audience",
        "Main insight: 3 practical takeaways",
        "Proof: examples/data points",
        "CTA: what to do next",
    ]


def create_card(idea_id: int, topic: str, summary: str, sources: List[dict], outline: List[str]) -> tuple[str, str]:
    title = f"Content Idea: {topic}"
    lines = [f"# {title}", "", "## Summary", summary, "", "## Sources"]
    for s in sources[:12]:
        lines.append(f"- [{s.get('platform','kb')}] {s.get('title','')} — {s.get('url','')}")
    lines += ["", "## Suggested Outline"] + [f"- {o}" for o in outline]
    body = "\n".join(lines)
    path = CARDS_DIR / f"idea_{idea_id}.md"
    path.write_text(body, encoding="utf-8")
    return title, body


def post_to_pm(title: str, body: str) -> tuple[str, str]:
    webhook = os.getenv("PM_WEBHOOK_URL", "").strip()
    if not webhook:
        return "local_markdown", ""
    try:
        r = requests.post(webhook, json={"title": title, "body": body}, timeout=12)
        r.raise_for_status()
        ext = r.text[:120]
        return "webhook", ext
    except Exception:
        return "webhook", "failed"


def handle_trigger(text: str, keyword: str, thread_id: str, threshold: float) -> dict:
    m = re.search(re.escape(keyword) + r"\s*:?\s*(.+)$", text, flags=re.I)
    if not m:
        return {"ok": False, "error": f"Trigger keyword '{keyword}' not found."}

    topic = m.group(1).strip()
    conn = connect_ideas()

    gate = find_duplicate_gate(conn, topic, threshold)
    now = now_iso()
    topic_vec = hash_embed(topic)

    if gate.get("blocked"):
        conn.execute(
            """
            INSERT INTO ideas(topic, summary, sources_json, outline_json, status, duplicate_of, similarity, embedding, thread_id, created_at, updated_at)
            VALUES(?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                topic,
                "Blocked by semantic dedupe gate.",
                "[]",
                "[]",
                "duplicate",
                gate.get("idea_id"),
                gate.get("similarity"),
                vec_to_blob(topic_vec),
                thread_id,
                now,
                now,
            ),
        )
        conn.commit()
        return {
            "ok": True,
            "blocked": True,
            "reply": f"Skipped: '{topic}' is too similar ({gate.get('similarity'):.2f}) to idea #{gate.get('idea_id')} ('{gate.get('topic')}').",
        }

    kb = search_kb(topic)
    social = search_social(topic)
    sources = kb + social
    summary = f"Idea around '{topic}'. Found {len(kb)} related KB sources and {len(social)} external discourse hits."
    outline = build_outline(topic)

    cur = conn.execute(
        """
        INSERT INTO ideas(topic, summary, sources_json, outline_json, status, duplicate_of, similarity, embedding, thread_id, created_at, updated_at)
        VALUES(?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            topic,
            summary,
            json.dumps(sources),
            json.dumps(outline),
            "proposed",
            None,
            None,
            vec_to_blob(topic_vec),
            thread_id,
            now,
            now,
        ),
    )
    idea_id = cur.lastrowid
    title, body = create_card(idea_id, topic, summary, sources, outline)
    tool_name, ext_id = post_to_pm(title, body)

    conn.execute(
        "INSERT INTO cards(idea_id, title, body, tool_name, external_id, created_at) VALUES(?,?,?,?,?,?)",
        (idea_id, title, body, tool_name, ext_id, now),
    )
    conn.commit()

    return {
        "ok": True,
        "blocked": False,
        "idea_id": idea_id,
        "topic": topic,
        "reply": f"Done: content idea captured as #{idea_id} ('{topic}'). Card created via {tool_name} and ready for review.",
        "kb_hits": len(kb),
        "social_hits": len(social),
    }


def list_ideas(status: str, limit: int) -> List[dict]:
    conn = connect_ideas()
    where = ""
    params: list = []
    if status:
        where = "WHERE status=?"
        params.append(status)
    params.append(limit)
    rows = conn.execute(
        f"SELECT id, topic, status, similarity, duplicate_of, created_at FROM ideas {where} ORDER BY id DESC LIMIT ?",
        params,
    ).fetchall()
    return [
        {
            "id": r[0],
            "topic": r[1],
            "status": r[2],
            "similarity": r[3],
            "duplicate_of": r[4],
            "created_at": r[5],
        }
        for r in rows
    ]


def main() -> int:
    ap = argparse.ArgumentParser(description="Content idea pipeline + dedupe gate")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("preflight")

    trig = sub.add_parser("trigger")
    trig.add_argument("--text", required=True)
    trig.add_argument("--keyword", default="content idea")
    trig.add_argument("--thread-id", default="")
    trig.add_argument("--dedupe-threshold", type=float, default=0.40)

    ls = sub.add_parser("list-ideas")
    ls.add_argument("--status", default="")
    ls.add_argument("--limit", type=int, default=50)

    args = ap.parse_args()

    if args.cmd == "preflight":
        print(json.dumps(preflight(), indent=2))
        return 0
    if args.cmd == "trigger":
        print(json.dumps(handle_trigger(args.text, args.keyword, args.thread_id, args.dedupe_threshold), indent=2))
        return 0
    if args.cmd == "list-ideas":
        print(json.dumps(list_ideas(args.status, args.limit), indent=2))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
