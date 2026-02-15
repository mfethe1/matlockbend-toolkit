from __future__ import annotations

import json
import sqlite3
import time
from dataclasses import dataclass
from typing import Any, Iterable, Optional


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

    def __init__(self, path: str = "./memory.db"):
        self.path = path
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
            conn.execute("create index if not exists idx_memories_created_at on memories(created_at);")
            conn.execute("create index if not exists idx_memories_agent on memories(agent);")

    def add(self, *, id: str, text: str, agent: str = "unknown", kind: str = "note", meta: Optional[dict[str, Any]] = None) -> None:
        meta = meta or {}
        created_at = int(time.time())
        with self._conn() as conn:
            conn.execute(
                "insert or replace into memories (id, created_at, agent, kind, text, meta_json) values (?, ?, ?, ?, ?, ?)" ,
                (id, created_at, agent, kind, text, json.dumps(meta, ensure_ascii=False)),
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
        """Placeholder: FTS5 + embeddings come next. For now do naive LIKE."""
        like = f"%{query}%"
        with self._conn() as conn:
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
