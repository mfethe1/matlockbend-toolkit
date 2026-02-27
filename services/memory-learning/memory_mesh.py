#!/usr/bin/env python3
"""
Memory Mesh — Cross-Agent Memory Propagation via NATS JetStream

Publishes memory events to NATS subjects so all agents get real-time
notification of new learnings, decisions, and skills from any agent.

Subjects:
  memory.written.{agent}    — new memory stored
  memory.linked.{agent}     — memory linked to existing knowledge
  memory.retrieved.{agent}  — memory was useful (retrieval signal)
  memory.evolved             — evolution pass completed

Agents subscribe to memory.> to stay current on team knowledge.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any, Optional

# NATS connection — Railway or local
NATS_URL = os.getenv("NATS_URL") or os.getenv("RAILWAY_NATS_URL", "")

# Try import nats; graceful fallback if not installed
try:
    import asyncio
    import nats as nats_lib
    NATS_AVAILABLE = True
except ImportError:
    NATS_AVAILABLE = False

# File-based fallback when NATS is unavailable
FALLBACK_LOG = os.getenv(
    "MEMORY_MESH_LOG",
    "/Users/mfethe/openclaw-shared/workspace/services/memory-learning/mesh_events.jsonl",
)


@dataclass
class MemoryEvent:
    event_type: str  # written, linked, retrieved, evolved
    agent: str
    memory_id: str = ""
    content_preview: str = ""
    kind: str = ""
    tags: list = None
    metadata: dict = None
    timestamp: float = 0.0

    def __post_init__(self):
        if self.tags is None:
            self.tags = []
        if self.metadata is None:
            self.metadata = {}
        if not self.timestamp:
            self.timestamp = time.time()

    def to_dict(self) -> dict:
        return {
            "event_type": self.event_type,
            "agent": self.agent,
            "memory_id": self.memory_id,
            "content_preview": self.content_preview[:200],
            "kind": self.kind,
            "tags": self.tags,
            "metadata": self.metadata,
            "timestamp": self.timestamp,
        }

    @property
    def subject(self) -> str:
        if self.event_type == "evolved":
            return "memory.evolved"
        return f"memory.{self.event_type}.{self.agent}"


def _write_fallback(event: MemoryEvent):
    """File-based fallback when NATS is unavailable."""
    try:
        with open(FALLBACK_LOG, "a") as f:
            f.write(json.dumps(event.to_dict()) + "\n")
    except Exception:
        pass


async def _publish_nats(event: MemoryEvent) -> bool:
    """Publish to NATS JetStream."""
    if not NATS_AVAILABLE or not NATS_URL:
        return False
    try:
        nc = await nats_lib.connect(NATS_URL)
        js = nc.jetstream()

        # Ensure stream exists
        try:
            await js.find_stream_by_subject("memory.>")
        except Exception:
            await js.add_stream(name="MEMORY_EVENTS", subjects=["memory.>"])

        await js.publish(
            event.subject,
            json.dumps(event.to_dict()).encode(),
        )
        await nc.close()
        return True
    except Exception:
        return False


def publish(event: MemoryEvent) -> dict:
    """
    Publish a memory event. Tries NATS first, falls back to file log.
    Synchronous wrapper for cross-gateway compatibility.
    """
    nats_ok = False

    if NATS_AVAILABLE and NATS_URL:
        try:
            loop = asyncio.new_event_loop()
            nats_ok = loop.run_until_complete(_publish_nats(event))
            loop.close()
        except Exception:
            nats_ok = False

    if not nats_ok:
        _write_fallback(event)

    return {
        "published": True,
        "transport": "nats" if nats_ok else "file",
        "subject": event.subject,
    }


def publish_memory_written(agent: str, memory_id: str, content: str, kind: str, tags: list[str] = None) -> dict:
    return publish(MemoryEvent(
        event_type="written",
        agent=agent,
        memory_id=memory_id,
        content_preview=content,
        kind=kind,
        tags=tags or [],
    ))


def publish_memory_linked(agent: str, memory_id: str, linked_to: str, relationship: str) -> dict:
    return publish(MemoryEvent(
        event_type="linked",
        agent=agent,
        memory_id=memory_id,
        metadata={"linked_to": linked_to, "relationship": relationship},
    ))


def publish_memory_retrieved(agent: str, memory_id: str) -> dict:
    return publish(MemoryEvent(
        event_type="retrieved",
        agent=agent,
        memory_id=memory_id,
    ))


def publish_evolution_complete(stats: dict) -> dict:
    return publish(MemoryEvent(
        event_type="evolved",
        agent="system",
        metadata=stats,
    ))


def read_fallback_events(since_ts: float = 0, limit: int = 100) -> list[dict]:
    """Read recent events from the file fallback log."""
    events = []
    try:
        with open(FALLBACK_LOG) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                ev = json.loads(line)
                if ev.get("timestamp", 0) >= since_ts:
                    events.append(ev)
                    if len(events) >= limit:
                        break
    except FileNotFoundError:
        pass
    return events


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "test":
        result = publish_memory_written(
            agent="macklemore",
            memory_id="test-001",
            content="Test memory event from Memory Mesh",
            kind="fact",
            tags=["test"],
        )
        print(json.dumps(result, indent=2))
    elif len(sys.argv) > 1 and sys.argv[1] == "tail":
        since = float(sys.argv[2]) if len(sys.argv) > 2 else 0
        events = read_fallback_events(since)
        for ev in events:
            print(json.dumps(ev))
    else:
        print("Usage:")
        print("  python memory_mesh.py test    — Publish test event")
        print("  python memory_mesh.py tail [since_ts]  — Read recent events")
