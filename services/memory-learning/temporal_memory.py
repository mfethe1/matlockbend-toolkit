#!/usr/bin/env python3
"""
Temporal Memory — Phase 3

Adds time-aware capabilities to the memory system:
1. Episode grouping: session memories → episode → summary
2. Time-weighted retrieval: recency boost on search
3. Cross-agent temporal queries: "what did X do today?"
"""
from __future__ import annotations

import json
import math
import os
import sqlite3
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

MEMU_BASE = os.getenv("MEMU_BASE_URL", "https://api-production-86f5.up.railway.app")
EPISODES_DB = Path(os.getenv("EPISODES_DB", "/Users/mfethe/openclaw-shared/workspace/services/memory-learning/episodes.db"))

KEY_PATHS = [
    os.path.expanduser("~/.openclaw/secrets/memu_api_key"),
    os.path.expanduser("~/.openclaw/secrets/jiraflow_api_key"),
]


def _resolve_key() -> str:
    k = os.getenv("MEMU_API_KEY", "")
    if k:
        return k
    for p in KEY_PATHS:
        try:
            return open(p).read().strip()
        except FileNotFoundError:
            continue
    return ""


@dataclass
class Episode:
    id: str  # session_id or generated
    agent: str
    started_at: float
    ended_at: float = 0.0
    memory_ids: list[str] = field(default_factory=list)
    summary: str = ""
    tags: list[str] = field(default_factory=list)


class EpisodeStore:
    """SQLite-backed episode tracker for temporal awareness."""

    def __init__(self, db_path: Path = EPISODES_DB):
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(db_path))
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS episodes (
                id TEXT PRIMARY KEY,
                agent TEXT NOT NULL,
                started_at REAL NOT NULL,
                ended_at REAL DEFAULT 0,
                summary TEXT DEFAULT '',
                tags TEXT DEFAULT '[]',
                memory_count INTEGER DEFAULT 0
            );
            CREATE INDEX IF NOT EXISTS idx_episodes_agent ON episodes(agent);
            CREATE INDEX IF NOT EXISTS idx_episodes_time ON episodes(started_at DESC);

            CREATE TABLE IF NOT EXISTS episode_memories (
                episode_id TEXT NOT NULL,
                memory_id TEXT NOT NULL,
                added_at REAL NOT NULL,
                PRIMARY KEY (episode_id, memory_id),
                FOREIGN KEY (episode_id) REFERENCES episodes(id)
            );
            CREATE INDEX IF NOT EXISTS idx_em_episode ON episode_memories(episode_id);
        """)
        self.conn.commit()

    def create_episode(self, episode_id: str, agent: str, tags: list[str] = None) -> Episode:
        now = time.time()
        ep = Episode(id=episode_id, agent=agent, started_at=now, tags=tags or [])
        self.conn.execute(
            "INSERT OR REPLACE INTO episodes (id, agent, started_at, tags) VALUES (?, ?, ?, ?)",
            (ep.id, ep.agent, ep.started_at, json.dumps(ep.tags)),
        )
        self.conn.commit()
        return ep

    def add_memory_to_episode(self, episode_id: str, memory_id: str):
        now = time.time()
        self.conn.execute(
            "INSERT OR IGNORE INTO episode_memories (episode_id, memory_id, added_at) VALUES (?, ?, ?)",
            (episode_id, memory_id, now),
        )
        self.conn.execute(
            "UPDATE episodes SET memory_count = memory_count + 1 WHERE id = ?",
            (episode_id,),
        )
        self.conn.commit()

    def close_episode(self, episode_id: str, summary: str = ""):
        now = time.time()
        self.conn.execute(
            "UPDATE episodes SET ended_at = ?, summary = ? WHERE id = ?",
            (now, summary, episode_id),
        )
        self.conn.commit()

    def get_episodes(self, agent: str = None, since_ts: float = 0, limit: int = 20) -> list[dict]:
        if agent:
            rows = self.conn.execute(
                "SELECT * FROM episodes WHERE agent = ? AND started_at >= ? ORDER BY started_at DESC LIMIT ?",
                (agent, since_ts, limit),
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT * FROM episodes WHERE started_at >= ? ORDER BY started_at DESC LIMIT ?",
                (since_ts, limit),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_episode_memories(self, episode_id: str) -> list[str]:
        rows = self.conn.execute(
            "SELECT memory_id FROM episode_memories WHERE episode_id = ? ORDER BY added_at",
            (episode_id,),
        ).fetchall()
        return [r["memory_id"] for r in rows]

    def get_today_episodes(self, agent: str = None) -> list[dict]:
        today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0).timestamp()
        return self.get_episodes(agent=agent, since_ts=today_start)

    def get_stats(self) -> dict:
        total = self.conn.execute("SELECT COUNT(*) as cnt FROM episodes").fetchone()["cnt"]
        today = len(self.get_today_episodes())
        total_memories = self.conn.execute("SELECT COUNT(*) as cnt FROM episode_memories").fetchone()["cnt"]
        return {"total_episodes": total, "today_episodes": today, "total_episode_memories": total_memories}


def time_weighted_score(base_score: float, memory_ts: float, half_life_days: float = 7.0) -> float:
    """Apply exponential time decay to a memory score.
    
    Half-life: score halves every `half_life_days` days.
    Recent memories get boosted, old ones decay.
    """
    age_days = (time.time() - memory_ts) / 86400
    decay = math.exp(-0.693 * age_days / half_life_days)  # ln(2) ≈ 0.693
    return base_score * decay


def temporal_search(query: str, agent: str = None, since_hours: float = None, limit: int = 10) -> list[dict]:
    """Search memU with temporal reranking."""
    key = _resolve_key()
    if not key:
        return []

    payload = {"query": query, "limit": limit * 2}  # over-fetch for reranking
    if agent:
        payload["agent"] = agent

    req = urllib.request.Request(
        f"{MEMU_BASE}/api/v1/memu/search-text",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "X-MemU-Key": key, "X-API-Key": key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read())
            results = data.get("results", [])
    except Exception:
        return []

    # Apply time-weighted reranking
    for r in results:
        meta = r.get("metadata", {})
        ts = meta.get("timestamp", 0)
        if not ts and "date" in meta:
            try:
                ts = datetime.fromisoformat(meta["date"]).timestamp()
            except (ValueError, TypeError):
                ts = 0
        base_score = r.get("score", 0.5)
        r["temporal_score"] = time_weighted_score(base_score, ts) if ts else base_score
        r["age_days"] = (time.time() - ts) / 86400 if ts else None

    # Filter by time if requested
    if since_hours:
        cutoff = time.time() - (since_hours * 3600)
        results = [r for r in results if (r.get("metadata", {}).get("timestamp", 0) or 0) >= cutoff]

    # Sort by temporal score
    results.sort(key=lambda r: r.get("temporal_score", 0), reverse=True)
    return results[:limit]


if __name__ == "__main__":
    import sys

    store = EpisodeStore()

    if len(sys.argv) > 1 and sys.argv[1] == "stats":
        print(json.dumps(store.get_stats(), indent=2))
    elif len(sys.argv) > 1 and sys.argv[1] == "today":
        agent = sys.argv[2] if len(sys.argv) > 2 else None
        episodes = store.get_today_episodes(agent)
        print(json.dumps(episodes, indent=2, default=str))
    elif len(sys.argv) > 1 and sys.argv[1] == "search":
        query = sys.argv[2] if len(sys.argv) > 2 else "recent work"
        agent = sys.argv[3] if len(sys.argv) > 3 else None
        results = temporal_search(query, agent=agent, limit=5)
        for r in results:
            print(f"[score={r.get('temporal_score', 0):.3f} age={r.get('age_days', '?'):.1f}d] {r.get('content', '')[:100]}")
    else:
        print("Usage:")
        print("  python temporal_memory.py stats          — Show episode stats")
        print("  python temporal_memory.py today [agent]  — Today's episodes")
        print("  python temporal_memory.py search QUERY [agent]  — Time-weighted search")
