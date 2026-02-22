from __future__ import annotations

import json
import re
import sqlite3
import time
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
        with self._conn() as conn:
            conn.execute(
                "insert or replace into memories (id, created_at, agent, kind, text, meta_json) values (?, ?, ?, ?, ?, ?)",
                (id, created_at, agent, kind, final_text, json.dumps(meta, ensure_ascii=False)),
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
