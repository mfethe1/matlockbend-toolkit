"""
STM/LTM memory tier — inspired by AgeMem (arXiv:2601.01885).

Short-Term Memory (STM): recent, high-recency, evicts after TTL or capacity.
Long-Term Memory (LTM): consolidated, deduplicated, persisted.

Actions: store → STM, consolidate STM→LTM (on eviction/flush), retrieve (STM+LTM), forget.
"""
from __future__ import annotations

import itertools
import json
import sqlite3
import time
from dataclasses import asdict, dataclass, field
from typing import Any, List, Optional

_id_counter = itertools.count()

from memory_store import MemoryStore


STM_TTL_SECONDS = 3600          # 1 hour before forced consolidation
STM_CAPACITY = 20               # max items in STM before flush
SIMILARITY_MERGE_THRESHOLD = 0.85  # cosine sim threshold for dedup/merge on LTM write


@dataclass
class STMRecord:
    id: str
    text: str
    agent: str
    kind: str
    meta: dict[str, Any]
    created_at: float = field(default_factory=time.time)
    access_count: int = 0
    last_accessed: float = field(default_factory=time.time)


class AgeMem:
    """Two-tier STM/LTM memory with consolidation and decay."""

    def __init__(self, db_path: str = "memory.db"):
        self._store = MemoryStore(db_path)
        self._stm: list[STMRecord] = []
        self._init_ltm_schema()

    def _init_ltm_schema(self) -> None:
        conn = self._store._conn()
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ltm_records (
                id TEXT PRIMARY KEY,
                text TEXT NOT NULL,
                agent TEXT,
                kind TEXT,
                meta TEXT,
                created_at REAL,
                access_count INTEGER DEFAULT 0,
                consolidation_count INTEGER DEFAULT 1,
                last_consolidated REAL
            )
        """)
        conn.commit()

    def _conn(self) -> sqlite3.Connection:
        return self._store._conn()

    # ── STM ops ──────────────────────────────────────────────────────────────

    def store(self, text: str, agent: str = "rosie", kind: str = "observation",
              meta: Optional[dict] = None) -> STMRecord:
        """Add item to STM. Triggers consolidation if at capacity."""
        rec = STMRecord(
            id=f"stm-{int(time.time()*1000)}-{next(_id_counter)}",
            text=text, agent=agent, kind=kind,
            meta=meta or {},
        )
        self._stm.append(rec)
        if len(self._stm) >= STM_CAPACITY:
            self.consolidate()
        return rec

    def _stm_expired(self) -> list[STMRecord]:
        now = time.time()
        return [r for r in self._stm if now - r.created_at > STM_TTL_SECONDS]

    # ── Consolidation ─────────────────────────────────────────────────────────

    def consolidate(self, force_all: bool = False) -> int:
        """Move expired (or all) STM items to LTM. Returns count consolidated."""
        to_move = self._stm if force_all else self._stm_expired()
        if not to_move:
            return 0

        conn = self._conn()
        moved = 0
        for rec in to_move:
            # Check for near-duplicate in LTM via FTS
            existing = self._ltm_fuzzy_match(rec.text, conn)
            if existing:
                # Merge: bump consolidation_count and update text if longer
                merged_text = rec.text if len(rec.text) > len(existing["text"]) else existing["text"]
                conn.execute("""
                    UPDATE ltm_records
                    SET consolidation_count = consolidation_count + 1,
                        last_consolidated = ?,
                        text = ?
                    WHERE id = ?
                """, (time.time(), merged_text, existing["id"]))
            else:
                conn.execute("""
                    INSERT OR IGNORE INTO ltm_records
                        (id, text, agent, kind, meta, created_at, last_consolidated)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    rec.id, rec.text, rec.agent, rec.kind,
                    json.dumps(rec.meta), rec.created_at, time.time()
                ))
            moved += 1

        conn.commit()
        # Remove moved items from STM
        move_ids = {r.id for r in to_move}
        self._stm = [r for r in self._stm if r.id not in move_ids]
        return moved

    def _ltm_fuzzy_match(self, text: str, conn: sqlite3.Connection) -> Optional[dict]:
        """Simple keyword overlap check for near-duplicate detection."""
        words = set(text.lower().split())
        if len(words) < 3:
            return None
        # Use first 3 words as FTS query
        query_terms = " ".join(list(words)[:3])
        try:
            row = conn.execute(
                "SELECT id, text FROM ltm_records WHERE text LIKE ? LIMIT 1",
                (f"%{list(words)[0]}%",)
            ).fetchone()
            if row:
                overlap = words & set(row[1].lower().split())
                if len(overlap) / max(len(words), 1) >= SIMILARITY_MERGE_THRESHOLD:
                    return {"id": row[0], "text": row[1]}
        except Exception:
            pass
        return None

    # ── Retrieval ────────────────────────────────────────────────────────────

    def retrieve(self, query: str, k: int = 5) -> list[dict]:
        """Search STM first (recency priority), then LTM."""
        results = []

        # STM: linear scan, bump access_count
        q_lower = query.lower()
        stm_hits = []
        for rec in self._stm:
            if any(w in rec.text.lower() for w in q_lower.split() if len(w) > 3):
                rec.access_count += 1
                rec.last_accessed = time.time()
                stm_hits.append({"source": "STM", "id": rec.id, "text": rec.text,
                                  "agent": rec.agent, "kind": rec.kind})
        results.extend(stm_hits[:k])

        # LTM: simple LIKE search
        remaining = k - len(results)
        if remaining > 0:
            conn = self._conn()
            first_word = q_lower.split()[0] if q_lower.split() else ""
            rows = conn.execute(
                "SELECT id, text, agent, kind, consolidation_count FROM ltm_records "
                "WHERE text LIKE ? ORDER BY consolidation_count DESC LIMIT ?",
                (f"%{first_word}%", remaining)
            ).fetchall()
            for row in rows:
                results.append({"source": "LTM", "id": row[0], "text": row[1],
                                 "agent": row[2], "kind": row[3],
                                 "consolidation_count": row[4]})

        return results

    # ── Forget ───────────────────────────────────────────────────────────────

    def forget(self, item_id: str) -> bool:
        """Remove from STM or LTM."""
        stm_before = len(self._stm)
        self._stm = [r for r in self._stm if r.id != item_id]
        if len(self._stm) < stm_before:
            return True
        conn = self._conn()
        cur = conn.execute("DELETE FROM ltm_records WHERE id = ?", (item_id,))
        conn.commit()
        return cur.rowcount > 0

    # ── Status ───────────────────────────────────────────────────────────────

    def status(self) -> dict:
        conn = self._conn()
        ltm_count = conn.execute("SELECT COUNT(*) FROM ltm_records").fetchone()[0]
        expired = len(self._stm_expired())
        return {
            "stm_items": len(self._stm),
            "stm_expired": expired,
            "ltm_items": ltm_count,
            "stm_capacity": STM_CAPACITY,
            "stm_ttl_s": STM_TTL_SECONDS,
        }
