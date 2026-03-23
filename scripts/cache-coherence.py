#!/usr/bin/env python3
"""
ACS Cache Coherence — MESI-style invalidation for agent shared state.

Implements read/write wrappers with SHA-256 content hashing and a local
JSON cache.  When NATS is available, write operations publish an
invalidation message so peer agents mark their caches stale.

Phase 1 scope (proof-of-concept):
  - Local per-agent cache file: ~/.openclaw/agents/<id>/cache-coherence.json
  - read_shared / write_shared wrappers
  - NATS invalidation publish (best-effort, fails silently)
  - 2-hour TTL safety net for stale entries
  - CLI for manual inspect / invalidate / stats

Usage (library):
    from cache_coherence import SharedFileCache
    cache = SharedFileCache(agent_id="winnie")
    content = cache.read("BACKLOG.md")  # cache hit or disk read
    cache.write("BACKLOG.md", new_content)  # write + publish invalidation

Usage (CLI):
    python cache-coherence.py status          # show cache state
    python cache-coherence.py invalidate FILE # mark a file invalid
    python cache-coherence.py stats           # hit/miss metrics
    python cache-coherence.py clear           # wipe cache

Source: memory/acs-cache-coherence-spec-2026-03-22.md
"""
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Dict, Any

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
DEFAULT_TTL_SECONDS = 2 * 3600  # 2-hour safety net
NATS_SUBJECT = "agent.cache.invalidate"
CACHE_VERSION = 1

# Files worth caching (priority order from spec)
TRACKED_FILES = [
    "BACKLOG.md",
    "shared-state.json",
    "status/lenny.json",
    "status/macklemore.json",
    "status/rosie.json",
    "status/winnie.json",
    "SKILLBANK.md",
    "FAILURES.md",
]

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _sha256(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _now_ts() -> float:
    return time.time()


# ---------------------------------------------------------------------------
# NATS integration (best-effort)
# ---------------------------------------------------------------------------

def _nats_publish(subject: str, payload: dict) -> bool:
    """Publish a NATS message.  Returns True on success."""
    try:
        import subprocess
        msg = json.dumps(payload)
        result = subprocess.run(
            ["nats", "pub", subject, msg],
            capture_output=True, text=True, timeout=5,
        )
        return result.returncode == 0
    except Exception:
        return False


# ---------------------------------------------------------------------------
# SharedFileCache
# ---------------------------------------------------------------------------

class SharedFileCache:
    """Per-agent local file cache with MESI-style states."""

    def __init__(
        self,
        agent_id: str,
        base_dir: Optional[str] = None,
        ttl: int = DEFAULT_TTL_SECONDS,
    ):
        self.agent_id = agent_id
        self.ttl = ttl

        if base_dir:
            self._cache_dir = Path(base_dir)
        else:
            self._cache_dir = (
                Path.home() / ".openclaw" / "agents" / agent_id
            )
        self._cache_dir.mkdir(parents=True, exist_ok=True)
        self._cache_file = self._cache_dir / "cache-coherence.json"
        self._metrics_file = self._cache_dir / "cache-metrics.json"
        self._store: Dict[str, Any] = {}
        self._metrics = {"hits": 0, "misses": 0, "invalidations_sent": 0, "invalidations_received": 0}
        self._load()

    # -- Persistence ---------------------------------------------------------

    def _load(self):
        if self._cache_file.exists():
            try:
                data = json.loads(self._cache_file.read_text("utf-8"))
                if data.get("version") == CACHE_VERSION:
                    self._store = data.get("entries", {})
            except (json.JSONDecodeError, OSError):
                self._store = {}
        if self._metrics_file.exists():
            try:
                self._metrics.update(
                    json.loads(self._metrics_file.read_text("utf-8"))
                )
            except (json.JSONDecodeError, OSError):
                pass

    def _save(self):
        payload = {"version": CACHE_VERSION, "entries": self._store}
        self._cache_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        self._metrics_file.write_text(json.dumps(self._metrics, indent=2), encoding="utf-8")

    # -- Core API -----------------------------------------------------------

    def read(self, file_path: str) -> str:
        """Read a shared file, using cache when valid."""
        entry = self._store.get(file_path)

        # Check cache validity
        if entry and entry.get("state") == "S":
            cached_at = entry.get("cached_ts", 0)
            if (_now_ts() - cached_at) < self.ttl:
                # Cache hit — return cached content
                self._metrics["hits"] += 1
                self._save()
                return entry.get("content", "")

        # Cache miss or invalid/expired — read from disk
        self._metrics["misses"] += 1
        content = self._read_disk(file_path)
        content_hash = _sha256(content)

        self._store[file_path] = {
            "state": "S",
            "hash": content_hash,
            "cached_ts": _now_ts(),
            "cached_at": _now_iso(),
            "content": content,
        }
        self._save()
        return content

    def write(self, file_path: str, content: str) -> bool:
        """Write a shared file, update cache, publish invalidation."""
        # Write to disk
        try:
            Path(file_path).write_text(content, encoding="utf-8")
        except OSError as e:
            print(f"[cache-coherence] disk write failed: {e}", file=sys.stderr)
            return False

        content_hash = _sha256(content)

        # Update own cache to M (Modified)
        self._store[file_path] = {
            "state": "M",
            "hash": content_hash,
            "cached_ts": _now_ts(),
            "cached_at": _now_iso(),
            "content": content,
        }

        # Publish NATS invalidation
        invalidation = {
            "file": file_path,
            "writer": self.agent_id,
            "hash": content_hash,
            "timestamp": _now_iso(),
        }
        published = _nats_publish(NATS_SUBJECT, invalidation)
        if published:
            self._metrics["invalidations_sent"] += 1

        self._save()
        return True

    def invalidate(self, file_path: str):
        """Mark a file as invalid (called when receiving peer invalidation)."""
        entry = self._store.get(file_path)
        if entry:
            entry["state"] = "I"
            self._metrics["invalidations_received"] += 1
            self._save()

    def invalidate_all(self):
        """Mark all entries invalid."""
        for entry in self._store.values():
            entry["state"] = "I"
        self._save()

    def clear(self):
        """Wipe cache entirely."""
        self._store = {}
        self._save()

    # -- Disk I/O -----------------------------------------------------------

    def _read_disk(self, file_path: str) -> str:
        """Read file from disk. Tries multiple resolution paths."""
        candidates = [
            Path(file_path),
            Path.home() / ".openclaw" / "workspace" / file_path,
            Path.home() / ".openclaw" / "workspace" / "shared_state" / file_path,
        ]
        for p in candidates:
            if p.exists():
                try:
                    return p.read_text("utf-8")
                except OSError:
                    continue
        return ""

    # -- Reporting ----------------------------------------------------------

    def status(self) -> dict:
        """Return current cache state for display."""
        result = {}
        for path, entry in self._store.items():
            age_s = _now_ts() - entry.get("cached_ts", 0)
            result[path] = {
                "state": entry.get("state", "?"),
                "hash": entry.get("hash", "?")[:12],
                "age": f"{age_s:.0f}s",
                "size": len(entry.get("content", "")),
                "expired": age_s >= self.ttl,
            }
        return result

    def stats(self) -> dict:
        total = self._metrics["hits"] + self._metrics["misses"]
        hit_rate = (self._metrics["hits"] / total * 100) if total > 0 else 0
        return {
            **self._metrics,
            "total_reads": total,
            "hit_rate": f"{hit_rate:.1f}%",
        }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _cli():
    import argparse
    parser = argparse.ArgumentParser(description="ACS Cache Coherence Manager")
    parser.add_argument("command", choices=["status", "invalidate", "stats", "clear", "warm"])
    parser.add_argument("file", nargs="?", help="File path (for invalidate)")
    parser.add_argument("--agent", default=os.environ.get("AGENT_ID", "winnie"))
    args = parser.parse_args()

    cache = SharedFileCache(agent_id=args.agent)

    if args.command == "status":
        st = cache.status()
        if not st:
            print("Cache is empty.")
        else:
            for path, info in st.items():
                flag = "EXPIRED" if info["expired"] else "OK"
                print(f"  [{info['state']}] {path}  hash={info['hash']}  age={info['age']}  size={info['size']}B  {flag}")

    elif args.command == "invalidate":
        if not args.file:
            print("Usage: cache-coherence.py invalidate <file>", file=sys.stderr)
            sys.exit(1)
        cache.invalidate(args.file)
        print(f"Invalidated: {args.file}")

    elif args.command == "stats":
        s = cache.stats()
        print(f"  Hits: {s['hits']}  Misses: {s['misses']}  Hit rate: {s['hit_rate']}")
        print(f"  Invalidations sent: {s['invalidations_sent']}  received: {s['invalidations_received']}")

    elif args.command == "clear":
        cache.clear()
        print("Cache cleared.")

    elif args.command == "warm":
        # Pre-warm cache with tracked files
        for f in TRACKED_FILES:
            content = cache.read(f)
            if content:
                print(f"  Warmed: {f} ({len(content)} bytes)")
            else:
                print(f"  Skip: {f} (not found)")
        print("Cache warm complete.")


if __name__ == "__main__":
    _cli()
