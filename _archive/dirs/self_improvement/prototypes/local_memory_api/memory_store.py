from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sqlite3
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Optional


@dataclass
class MemoryRecord:
    id: str
    created_at: int
    agent: str
    kind: str
    text: str
    meta: dict[str, Any]


class MemoryStore:
    """Local-only memory store (SQLite). Meant to emulate mem0-ish ergonomics."""

    EMBED_DIM = 64

    @staticmethod
    def _normalize_text(text: str, now: Optional[datetime] = None, subject: Optional[str] = None) -> str:
        """Best-effort normalization: relative time + lightweight coref expansion."""
        base = now or datetime.now(timezone.utc)
        date_map = {
            "today": base.date().isoformat(),
            "tomorrow": (base.date() + timedelta(days=1)).isoformat(),
            "yesterday": (base.date() - timedelta(days=1)).isoformat(),
        }
        out = text
        for rel, abs_date in date_map.items():
            out = re.sub(rf"\b{rel}\b", f"{rel} ({abs_date})", out, flags=re.IGNORECASE)

        if subject:
            # SimpleMem-inspired write enrichment: bind ambiguous pronouns to a known subject.
            out = re.sub(r"\b(it|this|that)\b", f"\\1 [{subject}]", out, flags=re.IGNORECASE)
        return out

    @classmethod
    def _embed_text(cls, text: str) -> list[float]:
        """Deterministic lightweight embedding (no external model dependency)."""
        vec = [0.0] * cls.EMBED_DIM
        tokens = re.findall(r"[a-z0-9]+", text.lower())
        if not tokens:
            return vec
        for tok in tokens:
            h = hashlib.blake2b(tok.encode("utf-8"), digest_size=16).digest()
            for i, b in enumerate(h):
                idx = i % cls.EMBED_DIM
                vec[idx] += ((b / 255.0) * 2.0) - 1.0
        norm = math.sqrt(sum(v * v for v in vec))
        if norm == 0:
            return vec
        return [v / norm for v in vec]

    @staticmethod
    def _cosine(a: list[float], b: list[float]) -> float:
        if not a or not b or len(a) != len(b):
            return 0.0
        return sum(x * y for x, y in zip(a, b))

    def _remote_embed_openai(self, text: str) -> list[float]:
        """Optional remote embedding adapter (mem0-style pluggable provider).

        Env:
        - MEMORY_OPENAI_API_KEY (required)
        - MEMORY_OPENAI_EMBED_MODEL (optional, default text-embedding-3-small)
        - MEMORY_OPENAI_BASE_URL (optional, default https://api.openai.com/v1)
        """
        api_key = os.getenv("MEMORY_OPENAI_API_KEY", "").strip()
        if not api_key:
            raise ValueError("MEMORY_OPENAI_API_KEY is required for embedding_provider=openai")

        model = os.getenv("MEMORY_OPENAI_EMBED_MODEL", "text-embedding-3-small").strip()
        base = os.getenv("MEMORY_OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        url = f"{base}/embeddings"
        payload = json.dumps({"model": model, "input": text}).encode("utf-8")

        req = urllib.request.Request(url, data=payload, method="POST")
        req.add_header("Content-Type", "application/json")
        req.add_header("Authorization", f"Bearer {api_key}")
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8")[:300]
            raise ValueError(f"openai embedding request failed: {e.code} {detail}") from e

        data = body.get("data") or []
        if not data:
            raise ValueError("openai embedding response missing data")
        vec = data[0].get("embedding")
        if not isinstance(vec, list) or not vec:
            raise ValueError("openai embedding response missing embedding vector")

        # Normalize to local EMBED_DIM for DB consistency (projection/padding).
        if len(vec) >= self.EMBED_DIM:
            out = [float(v) for v in vec[: self.EMBED_DIM]]
        else:
            out = [float(v) for v in vec] + [0.0] * (self.EMBED_DIM - len(vec))
        norm = math.sqrt(sum(v * v for v in out))
        return out if norm == 0 else [v / norm for v in out]

    def _remote_embed_voyage(self, text: str) -> list[float]:
        """Optional remote Voyage embedding adapter.

        Env:
        - MEMORY_VOYAGE_API_KEY (required)
        - MEMORY_VOYAGE_EMBED_MODEL (optional, default voyage-3-lite)
        - MEMORY_VOYAGE_BASE_URL (optional, default https://api.voyageai.com/v1)
        """
        api_key = os.getenv("MEMORY_VOYAGE_API_KEY", "").strip()
        if not api_key:
            raise ValueError("MEMORY_VOYAGE_API_KEY is required for embedding_provider=voyage")

        model = os.getenv("MEMORY_VOYAGE_EMBED_MODEL", "voyage-3-lite").strip()
        base = os.getenv("MEMORY_VOYAGE_BASE_URL", "https://api.voyageai.com/v1").rstrip("/")
        url = f"{base}/embeddings"
        payload = json.dumps({"model": model, "input": [text]}).encode("utf-8")

        req = urllib.request.Request(url, data=payload, method="POST")
        req.add_header("Content-Type", "application/json")
        req.add_header("Authorization", f"Bearer {api_key}")
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8")[:300]
            raise ValueError(f"voyage embedding request failed: {e.code} {detail}") from e

        data = body.get("data") or []
        if not data:
            raise ValueError("voyage embedding response missing data")
        vec = data[0].get("embedding")
        if not isinstance(vec, list) or not vec:
            raise ValueError("voyage embedding response missing embedding vector")

        if len(vec) >= self.EMBED_DIM:
            out = [float(v) for v in vec[: self.EMBED_DIM]]
        else:
            out = [float(v) for v in vec] + [0.0] * (self.EMBED_DIM - len(vec))
        norm = math.sqrt(sum(v * v for v in out))
        return out if norm == 0 else [v / norm for v in out]

    def _resolve_embedding(self, text: str) -> list[float]:
        """Feature-flagged embedding path.

        Providers:
        - local (default): deterministic hash embedding
        - openai: remote embedding API adapter (projected to EMBED_DIM)
        - voyage: remote embedding API adapter (projected to EMBED_DIM)
        - none: disable semantic embeddings (stores empty vector)
        - custom: provide embedding_fn callable in constructor

        Also records provider-level latency + call counters in `self.embedding_stats`.
        """
        started = time.perf_counter()
        source = self.embedding_provider
        try:
            if self.embedding_provider == "none":
                source = "none"
                return [0.0] * self.EMBED_DIM
            if self.embedding_fn is not None:
                source = "custom"
                vec = self.embedding_fn(text)
                if isinstance(vec, list) and len(vec) == self.EMBED_DIM:
                    return vec
                raise ValueError("custom embedding_fn must return list[float] with EMBED_DIM length")
            if self.embedding_provider == "openai":
                source = "openai"
                return self._remote_embed_openai(text)
            if self.embedding_provider == "voyage":
                source = "voyage"
                return self._remote_embed_voyage(text)
            source = "local"
            return self._embed_text(text)
        finally:
            latency_ms = (time.perf_counter() - started) * 1000.0
            stats = self.embedding_stats.setdefault(source, {"calls": 0, "latency_ms_total": 0.0, "latency_ms_avg": 0.0})
            stats["calls"] += 1
            stats["latency_ms_total"] += latency_ms
            stats["latency_ms_avg"] = stats["latency_ms_total"] / stats["calls"]

    def __init__(
        self,
        path: str = "./memory.db",
        embedding_provider: Optional[str] = None,
        embedding_fn: Optional[callable] = None,
    ):
        self.path = path
        self.embedding_provider = (embedding_provider or os.getenv("MEMORY_EMBED_PROVIDER", "local")).lower()
        self.embedding_fn = embedding_fn
        self.embedding_stats: dict[str, dict[str, float | int]] = {}
        self._init_db()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                create table if not exists memories (
                  id text primary key,
                  created_at integer not null,
                  agent text not null,
                  kind text not null,
                  text text not null,
                  meta_json text not null
                );
                """
            )
            # Migration-safe optional embedding column.
            cols = {r[1] for r in conn.execute("pragma table_info(memories)").fetchall()}
            if "embedding_json" not in cols:
                conn.execute("alter table memories add column embedding_json text")

            conn.execute("create index if not exists idx_memories_created_at on memories(created_at);")
            conn.execute("create index if not exists idx_memories_agent on memories(agent);")

            # FTS5 (best-effort). If the build of SQLite lacks FTS5, we keep
            # working with a LIKE fallback.
            try:
                conn.execute(
                    """
                    create virtual table if not exists memories_fts using fts5(
                      id UNINDEXED,
                      text,
                      agent,
                      kind,
                      content='memories',
                      content_rowid='rowid'
                    );
                    """
                )
                # Keep FTS table in sync.
                conn.execute(
                    """
                    create trigger if not exists memories_ai after insert on memories begin
                      insert into memories_fts(rowid, id, text, agent, kind)
                      values (new.rowid, new.id, new.text, new.agent, new.kind);
                    end;
                    """
                )
                conn.execute(
                    """
                    create trigger if not exists memories_ad after delete on memories begin
                      insert into memories_fts(memories_fts, rowid, id, text, agent, kind)
                      values('delete', old.rowid, old.id, old.text, old.agent, old.kind);
                    end;
                    """
                )
                conn.execute(
                    """
                    create trigger if not exists memories_au after update on memories begin
                      insert into memories_fts(memories_fts, rowid, id, text, agent, kind)
                      values('delete', old.rowid, old.id, old.text, old.agent, old.kind);
                      insert into memories_fts(rowid, id, text, agent, kind)
                      values (new.rowid, new.id, new.text, new.agent, new.kind);
                    end;
                    """
                )

                # Backfill if this is the first time FTS exists.
                conn.execute(
                    """
                    insert into memories_fts(rowid, id, text, agent, kind)
                    select rowid, id, text, agent, kind from memories
                    where rowid not in (select rowid from memories_fts);
                    """
                )
            except sqlite3.OperationalError:
                # e.g., "no such module: fts5".
                pass

    def add(
        self,
        *,
        id: str,
        text: str,
        agent: str = "unknown",
        kind: str = "note",
        meta: Optional[dict[str, Any]] = None,
        normalize: bool = True,
    ) -> None:
        meta = dict(meta or {})
        created_at = int(time.time())
        subject = meta.get("subject") if isinstance(meta, dict) else None
        final_text = self._normalize_text(text, subject=subject) if normalize else text
        meta.setdefault("normalized", normalize)
        embedding = self._resolve_embedding(final_text)
        with self._conn() as conn:
            conn.execute(
                "insert or replace into memories (id, created_at, agent, kind, text, meta_json, embedding_json) values (?, ?, ?, ?, ?, ?, ?)",
                (id, created_at, agent, kind, final_text, json.dumps(meta, ensure_ascii=False), json.dumps(embedding)),
            )

    def get(self, id: str) -> Optional[MemoryRecord]:
        with self._conn() as conn:
            row = conn.execute("select * from memories where id = ?", (id,)).fetchone()
            if not row:
                return None
            return MemoryRecord(
                id=row["id"],
                created_at=row["created_at"],
                agent=row["agent"],
                kind=row["kind"],
                text=row["text"],
                meta=json.loads(row["meta_json"]),
            )

    def list(self, *, agent: Optional[str] = None, limit: int = 50) -> list[MemoryRecord]:
        q = "select * from memories"
        params: list[Any] = []
        if agent:
            q += " where agent = ?"
            params.append(agent)
        q += " order by created_at desc limit ?"
        params.append(limit)

        with self._conn() as conn:
            rows = conn.execute(q, params).fetchall()
            return [
                MemoryRecord(
                    id=r["id"],
                    created_at=r["created_at"],
                    agent=r["agent"],
                    kind=r["kind"],
                    text=r["text"],
                    meta=json.loads(r["meta_json"]),
                )
                for r in rows
            ]

    def search_fts(self, query: str, limit: int = 20) -> list[MemoryRecord]:
        """Search memories.

        Uses SQLite FTS5 if available; otherwise falls back to a naive LIKE.
        """
        with self._conn() as conn:
            try:
                rows = conn.execute(
                    """
                    select m.*
                    from memories_fts f
                    join memories m on m.rowid = f.rowid
                    where memories_fts match ?
                    order by bm25(memories_fts) asc
                    limit ?
                    """,
                    (query, limit),
                ).fetchall()
            except sqlite3.OperationalError:
                like = f"%{query}%"
                rows = conn.execute(
                    "select * from memories where text like ? order by created_at desc limit ?",
                    (like, limit),
                ).fetchall()

            return [
                MemoryRecord(
                    id=r["id"],
                    created_at=r["created_at"],
                    agent=r["agent"],
                    kind=r["kind"],
                    text=r["text"],
                    meta=json.loads(r["meta_json"]),
                )
                for r in rows
            ]

    def get_embedding_stats(self) -> dict[str, dict[str, float | int]]:
        return self.embedding_stats

    def search_semantic(self, query: str, limit: int = 20) -> list[MemoryRecord]:
        """Semantic retrieval via configured embedding provider (cosine ranking)."""
        qv = self._resolve_embedding(query)
        with self._conn() as conn:
            rows = conn.execute("select * from memories order by created_at desc limit 500").fetchall()
        scored: list[tuple[float, sqlite3.Row]] = []
        for r in rows:
            ev_raw = r["embedding_json"]
            if not ev_raw:
                continue
            try:
                ev = json.loads(ev_raw)
            except json.JSONDecodeError:
                continue
            scored.append((self._cosine(qv, ev), r))
        scored.sort(key=lambda x: x[0], reverse=True)
        top = [r for _, r in scored[:limit]]
        return [
            MemoryRecord(
                id=r["id"],
                created_at=r["created_at"],
                agent=r["agent"],
                kind=r["kind"],
                text=r["text"],
                meta=json.loads(r["meta_json"]),
            )
            for r in top
        ]

    def search_hybrid(self, query: str, limit: int = 20, rrf_k: int = 60) -> list[MemoryRecord]:
        """Hybrid retrieval via Reciprocal Rank Fusion (RRF).

        Fuses lexical (FTS/LIKE) and semantic rankings, inspired by production
        memory systems that combine sparse+dense recall for better robustness.
        """
        lexical = self.search_fts(query, limit=max(limit * 3, 20))
        semantic = self.search_semantic(query, limit=max(limit * 3, 20))

        scores: dict[str, float] = {}
        row_by_id: dict[str, MemoryRecord] = {}

        for rank, rec in enumerate(lexical, start=1):
            scores[rec.id] = scores.get(rec.id, 0.0) + (1.0 / (rrf_k + rank))
            row_by_id[rec.id] = rec

        for rank, rec in enumerate(semantic, start=1):
            scores[rec.id] = scores.get(rec.id, 0.0) + (1.0 / (rrf_k + rank))
            row_by_id[rec.id] = rec

        ranked_ids = sorted(scores.keys(), key=lambda rid: scores[rid], reverse=True)[:limit]
        return [row_by_id[rid] for rid in ranked_ids]
