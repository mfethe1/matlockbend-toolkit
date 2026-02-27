#!/usr/bin/env python3
"""
Memory Linker — A-Mem (Zettelkasten) Style Linking Layer

When a memory is written, this module:
1. Finds top-K similar existing memories via memU search
2. Creates bidirectional links between related memories
3. Generates context/tags enrichment
4. Periodic evolution: merge duplicates, strengthen connections, decay stale links

Inspired by A-Mem (arxiv.org/abs/2502.12110) — Zettelkasten for agents.
"""
from __future__ import annotations

import json
import os
import sqlite3
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

MEMU_BASE = os.getenv("MEMU_BASE_URL", "https://api-production-86f5.up.railway.app")
LINKS_DB = Path(os.getenv("LINKS_DB", "/Users/mfethe/openclaw-shared/workspace/services/memory-learning/memory_links.db"))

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
class MemoryLink:
    source_id: str
    target_id: str
    relationship: str  # similar, extends, contradicts, supersedes
    strength: float = 0.5  # 0-1, strengthened by co-retrieval
    created_at: float = field(default_factory=time.time)
    last_accessed: float = field(default_factory=time.time)


class LinkStore:
    """SQLite-backed link graph for memory relationships."""

    def __init__(self, db_path: Path = LINKS_DB):
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(db_path))
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_id TEXT NOT NULL,
                target_id TEXT NOT NULL,
                relationship TEXT NOT NULL DEFAULT 'similar',
                strength REAL NOT NULL DEFAULT 0.5,
                created_at REAL NOT NULL,
                last_accessed REAL NOT NULL,
                UNIQUE(source_id, target_id, relationship)
            );
            CREATE INDEX IF NOT EXISTS idx_links_source ON links(source_id);
            CREATE INDEX IF NOT EXISTS idx_links_target ON links(target_id);

            CREATE TABLE IF NOT EXISTS memory_meta (
                memory_id TEXT PRIMARY KEY,
                content_hash TEXT,
                agent TEXT,
                kind TEXT,
                retrieval_count INTEGER DEFAULT 0,
                quality_score REAL DEFAULT 0.5,
                last_retrieved REAL,
                created_at REAL NOT NULL,
                tags TEXT DEFAULT '[]'
            );
            CREATE INDEX IF NOT EXISTS idx_meta_agent ON memory_meta(agent);
            CREATE INDEX IF NOT EXISTS idx_meta_quality ON memory_meta(quality_score);
        """)
        self.conn.commit()

    def add_link(self, link: MemoryLink) -> bool:
        try:
            self.conn.execute(
                "INSERT OR REPLACE INTO links (source_id, target_id, relationship, strength, created_at, last_accessed) VALUES (?, ?, ?, ?, ?, ?)",
                (link.source_id, link.target_id, link.relationship, link.strength, link.created_at, link.last_accessed),
            )
            self.conn.commit()
            return True
        except Exception:
            return False

    def get_links(self, memory_id: str) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM links WHERE source_id = ? OR target_id = ? ORDER BY strength DESC",
            (memory_id, memory_id),
        ).fetchall()
        return [dict(r) for r in rows]

    def strengthen_link(self, source_id: str, target_id: str, boost: float = 0.1):
        self.conn.execute(
            "UPDATE links SET strength = MIN(1.0, strength + ?), last_accessed = ? WHERE source_id = ? AND target_id = ?",
            (boost, time.time(), source_id, target_id),
        )
        self.conn.commit()

    def decay_links(self, max_age_days: int = 30, decay_rate: float = 0.05):
        """Decay links that haven't been accessed recently."""
        cutoff = time.time() - (max_age_days * 86400)
        self.conn.execute(
            "UPDATE links SET strength = MAX(0.0, strength - ?) WHERE last_accessed < ?",
            (decay_rate, cutoff),
        )
        # Remove dead links
        self.conn.execute("DELETE FROM links WHERE strength <= 0.0")
        self.conn.commit()

    def track_memory(self, memory_id: str, agent: str, kind: str, content_hash: str, tags: list[str]):
        self.conn.execute(
            "INSERT OR REPLACE INTO memory_meta (memory_id, content_hash, agent, kind, created_at, tags) VALUES (?, ?, ?, ?, ?, ?)",
            (memory_id, content_hash, agent, kind, time.time(), json.dumps(tags)),
        )
        self.conn.commit()

    def record_retrieval(self, memory_id: str):
        self.conn.execute(
            "UPDATE memory_meta SET retrieval_count = retrieval_count + 1, last_retrieved = ?, quality_score = MIN(1.0, quality_score + 0.05) WHERE memory_id = ?",
            (time.time(), memory_id),
        )
        self.conn.commit()

    def get_stats(self) -> dict:
        links = self.conn.execute("SELECT COUNT(*) as cnt FROM links").fetchone()["cnt"]
        memories = self.conn.execute("SELECT COUNT(*) as cnt FROM memory_meta").fetchone()["cnt"]
        avg_strength = self.conn.execute("SELECT AVG(strength) as avg FROM links").fetchone()["avg"] or 0
        return {"total_links": links, "total_tracked": memories, "avg_link_strength": round(avg_strength, 3)}


def _memu_search(query: str, limit: int = 5) -> list[dict]:
    key = _resolve_key()
    if not key:
        return []
    url = f"{MEMU_BASE}/api/v1/memu/search-text?q={urllib.request.quote(query)}&limit={limit}"
    req = urllib.request.Request(url, headers={"X-MemU-Key": key, "X-API-Key": key})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())
            return data.get("results", [])
    except Exception:
        return []


def _word_overlap(a: str, b: str) -> float:
    wa = set(a.lower().split())
    wb = set(b.lower().split())
    if not wa or not wb:
        return 0.0
    return len(wa & wb) / max(len(wa), len(wb))


def link_new_memory(memory_id: str, content: str, agent: str, kind: str, tags: list[str], store: LinkStore | None = None) -> list[MemoryLink]:
    """
    After a memory is stored in memU, find related memories and create links.
    Returns the links created.
    """
    if store is None:
        store = LinkStore()

    # Track this memory
    content_hash = str(hash(content))
    store.track_memory(memory_id, agent, kind, content_hash, tags)

    # Find similar memories
    similar = _memu_search(content, limit=10)
    links_created = []

    for item in similar:
        target_id = str(item.get("id", ""))
        if target_id == memory_id:
            continue

        target_content = item.get("content", "")
        overlap = _word_overlap(content, target_content)

        if overlap < 0.2:
            continue  # too dissimilar

        # Determine relationship type
        if overlap > 0.8:
            relationship = "supersedes"  # near-duplicate
        elif kind == "learning" and "error" in target_content.lower():
            relationship = "extends"
        else:
            relationship = "similar"

        link = MemoryLink(
            source_id=memory_id,
            target_id=target_id,
            relationship=relationship,
            strength=min(1.0, overlap),
        )
        if store.add_link(link):
            links_created.append(link)

    return links_created


def get_linked_context(memory_id: str, store: LinkStore | None = None) -> list[dict]:
    """Get all linked memories for context enrichment."""
    if store is None:
        store = LinkStore()

    links = store.get_links(memory_id)
    context = []
    for link in links:
        other_id = link["target_id"] if link["source_id"] == memory_id else link["source_id"]
        # Could fetch from memU here for full content
        context.append({
            "linked_id": other_id,
            "relationship": link["relationship"],
            "strength": link["strength"],
        })
        store.record_retrieval(other_id)
    return context


def run_evolution(store: LinkStore | None = None) -> dict:
    """
    Periodic evolution pass:
    1. Decay old unused links
    2. Report stats
    """
    if store is None:
        store = LinkStore()

    store.decay_links(max_age_days=14, decay_rate=0.02)
    stats = store.get_stats()
    return {"evolved": True, **stats}


if __name__ == "__main__":
    import sys

    store = LinkStore()

    if len(sys.argv) > 1 and sys.argv[1] == "stats":
        print(json.dumps(store.get_stats(), indent=2))
    elif len(sys.argv) > 1 and sys.argv[1] == "evolve":
        result = run_evolution(store)
        print(json.dumps(result, indent=2))
    elif len(sys.argv) > 1 and sys.argv[1] == "links":
        memory_id = sys.argv[2] if len(sys.argv) > 2 else ""
        links = store.get_links(memory_id)
        print(json.dumps(links, indent=2, default=str))
    else:
        print("Usage:")
        print("  python memory_linker.py stats     — Show link graph stats")
        print("  python memory_linker.py evolve    — Run evolution pass")
        print("  python memory_linker.py links ID  — Show links for a memory")
