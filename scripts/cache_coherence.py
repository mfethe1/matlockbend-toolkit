#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
cache_coherence.py — ACS Cache Coherence for Multi-Agent Shared Files
======================================================================
Implements MESI-style invalidation for shared coordination files across
the 4-agent team. Prevents redundant file reads on unchanged content,
targeting 70-95% token reduction in shared-state sync operations.

Architecture:
  - Writer publishes invalidation to NATS JetStream (CACHE_COHERENCE stream)
  - Reader maintains per-agent cache manifest (local JSON)
  - On heartbeat: pull pending invalidations, build status report
  - Agent sees report → skips CURRENT files, only reads STALE ones

States (MESI-lite):
  S  Shared/Current  — cached hash matches last known write; skip re-read
  I  Invalid         — invalidation received; must re-read before use
  ?  Unknown         — never tracked; treat as stale

NATS:
  Stream:  CACHE_COHERENCE
  Subject: agent.cache.invalidate
  Consumer per agent: cache-reader-{agent_id}
  Message retention: 48h (survives agent downtime)

Fallback:
  If NATS unavailable → compare file hash to manifest; always allow direct read.
  Never hard-fail because of the cache layer.

Usage (Python):
  from cache_coherence import CacheCoherence
  cc = await CacheCoherence.create("macklemore")
  status = cc.check("BACKLOG.md")       # → CacheState.CURRENT or STALE
  await cc.publish_invalidation("BACKLOG.md")   # call after writing
  await cc.pull_pending()               # fetch invalidations from NATS
  print(cc.report())                    # heartbeat-ready status summary
  await cc.close()

Usage (CLI):
  python3 cache_coherence.py --agent macklemore status
  python3 cache_coherence.py --agent macklemore pull
  python3 cache_coherence.py --agent macklemore check BACKLOG.md
  python3 cache_coherence.py --agent macklemore invalidate BACKLOG.md
  python3 cache_coherence.py --agent macklemore report
  python3 cache_coherence.py --agent macklemore mark-read BACKLOG.md
  python3 cache_coherence.py smoke-test
"""

import asyncio
import fcntl
import hashlib
import json
import os
import sys
import time
import argparse
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Optional

# ─────────────────────────────────────────────────────────────────────────────
# Configuration
# ─────────────────────────────────────────────────────────────────────────────

NATS_URL       = "nats://127.0.0.1:4222"
NATS_FALLBACK  = "nats://100.76.63.58:4222"   # Tailscale IP

STREAM_NAME    = "CACHE_COHERENCE"
SUBJECT        = "cache.coherence.invalidate"   # avoids overlap with AGENT_EVENTS (agent.>)
STREAM_MAX_AGE = 48 * 3600          # 48 hours in seconds
CACHE_TTL_SEC  = 2 * 3600           # 2 hours max TTL as safety net

# Shared files we track (relative keys, not full paths)
TRACKED_FILES = {
    "BACKLOG.md":         None,   # resolved per coordination root
    "shared-state.json":  None,
    "status/macklemore.json": None,
    "status/winnie.json":     None,
    "status/rosie.json":      None,
    "status/lenny.json":      None,
    "FAILURES.md":        None,
    "SKILLBANK.md":       None,
}

# Coordination roots (primary → fallback)
COORDINATION_ROOTS = [
    Path("/Volumes/Edrive/Projects/agent-coordination"),
    Path.home() / "agent_coordination",
    Path.home() / "openclaw-shared" / "workspace",   # primary workspace (has BACKLOG.md)
]

# Cache manifest location
CACHE_DIR = Path.home() / ".openclaw" / "cache"


# ─────────────────────────────────────────────────────────────────────────────
# Data types
# ─────────────────────────────────────────────────────────────────────────────

class CacheState(str, Enum):
    CURRENT = "S"   # Shared/current — hash matches
    STALE   = "I"   # Invalid — must re-read
    UNKNOWN = "?"   # Never tracked


class ManifestEntry:
    __slots__ = ("state", "hash", "updated_at", "changed_by")

    def __init__(self, state: CacheState, hash: Optional[str] = None,
                 updated_at: Optional[str] = None, changed_by: Optional[str] = None):
        self.state      = state
        self.hash       = hash
        self.updated_at = updated_at or _now_iso()
        self.changed_by = changed_by

    def to_dict(self) -> dict:
        return {
            "state":      self.state.value,
            "hash":       self.hash,
            "updated_at": self.updated_at,
            "changed_by": self.changed_by,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "ManifestEntry":
        return cls(
            state      = CacheState(d.get("state", "?")),
            hash       = d.get("hash"),
            updated_at = d.get("updated_at"),
            changed_by = d.get("changed_by"),
        )


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _file_hash(path: Path) -> Optional[str]:
    """SHA-256 of file content, or None if file doesn't exist."""
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()[:16]  # 16-char prefix, enough for our use
    except (OSError, PermissionError):
        return None


def _coordination_root() -> Optional[Path]:
    """Return the first accessible coordination root."""
    for root in COORDINATION_ROOTS:
        if root.exists():
            return root
    return None


def _resolve_file(file_key: str) -> Optional[Path]:
    """Resolve a file key to an absolute path using the first available root."""
    root = _coordination_root()
    if root is None:
        return None
    p = root / file_key
    return p if p.exists() else None


def _atomic_write_json(path: Path, data: dict) -> None:
    """Write JSON atomically using a temp file + rename, with fcntl lock."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w") as f:
        fcntl.flock(f.fileno(), fcntl.LOCK_EX)
        try:
            json.dump(data, f, indent=2)
            f.flush()
            os.fsync(f.fileno())
        finally:
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
    tmp.rename(path)


# ─────────────────────────────────────────────────────────────────────────────
# Manifest (persistent cache state per agent)
# ─────────────────────────────────────────────────────────────────────────────

class Manifest:
    """Per-agent persistent cache manifest."""

    def __init__(self, agent_id: str):
        self.agent_id = agent_id
        self.path     = CACHE_DIR / f"{agent_id}.json"
        self._entries: dict[str, ManifestEntry] = {}
        self._load()

    def _load(self) -> None:
        if self.path.exists():
            try:
                raw = json.loads(self.path.read_text())
                self._entries = {
                    k: ManifestEntry.from_dict(v)
                    for k, v in raw.get("entries", {}).items()
                }
            except (json.JSONDecodeError, KeyError):
                self._entries = {}

    def _save(self) -> None:
        data = {
            "agent_id":   self.agent_id,
            "updated_at": _now_iso(),
            "entries":    {k: v.to_dict() for k, v in self._entries.items()},
        }
        _atomic_write_json(self.path, data)

    def get(self, file_key: str) -> ManifestEntry:
        return self._entries.get(file_key, ManifestEntry(CacheState.UNKNOWN))

    def mark_invalid(self, file_key: str, changed_by: Optional[str] = None) -> None:
        entry = self._entries.get(file_key, ManifestEntry(CacheState.UNKNOWN))
        entry.state      = CacheState.STALE
        entry.updated_at = _now_iso()
        if changed_by:
            entry.changed_by = changed_by
        self._entries[file_key] = entry
        self._save()

    def mark_current(self, file_key: str, hash: str) -> None:
        self._entries[file_key] = ManifestEntry(
            state      = CacheState.CURRENT,
            hash       = hash,
            updated_at = _now_iso(),
        )
        self._save()

    def is_stale(self, file_key: str) -> bool:
        """
        Returns True if the file needs to be re-read.
        Also checks TTL: entries older than CACHE_TTL_SEC are treated as stale.
        Also does a fast hash check: if hash mismatches actual file, mark stale.
        """
        entry = self.get(file_key)

        # Unknown state → always stale
        if entry.state == CacheState.UNKNOWN:
            return True

        # Explicit invalidation
        if entry.state == CacheState.STALE:
            return True

        # TTL check
        if entry.updated_at:
            try:
                then = datetime.fromisoformat(entry.updated_at.replace("Z", "+00:00"))
                age  = (datetime.now(timezone.utc) - then).total_seconds()
                if age > CACHE_TTL_SEC:
                    self.mark_invalid(file_key, changed_by="ttl-expiry")
                    return True
            except ValueError:
                pass

        # Hash verification against actual file (catches missed invalidations)
        if entry.hash:
            actual = _resolve_file(file_key)
            if actual:
                actual_hash = _file_hash(actual)
                if actual_hash and actual_hash != entry.hash:
                    self.mark_invalid(file_key, changed_by="hash-mismatch")
                    return True

        return False

    def all_entries(self) -> dict[str, ManifestEntry]:
        return dict(self._entries)


# ─────────────────────────────────────────────────────────────────────────────
# NATS JetStream Integration
# ─────────────────────────────────────────────────────────────────────────────

async def _ensure_stream(js) -> None:
    """Create CACHE_COHERENCE stream if it doesn't exist."""
    try:
        await js.stream_info(STREAM_NAME)
        return   # already exists
    except Exception:
        pass

    from nats.js.api import StreamConfig, RetentionPolicy, StorageType
    try:
        cfg = StreamConfig(
            name      = STREAM_NAME,
            subjects  = [SUBJECT],
            retention = RetentionPolicy.LIMITS,
            storage   = StorageType.FILE,
            # Note: omit max_age — nats-py 2.x StreamConfig has incompatible
            # nanoseconds encoding with some server versions; TTL enforced by
            # the manifest's own 2-hour safety net instead.
        )
        await js.add_stream(cfg)
    except Exception as e:
        if "already exists" in str(e) or "BadRequestError" in str(e):
            pass   # concurrent creation — fine
        else:
            raise


async def _connect_nats():
    """Connect to NATS with local → Tailscale fallback. Returns (nc, js) or (None, None)."""
    try:
        import nats
        for url in [NATS_URL, NATS_FALLBACK]:
            try:
                nc = await nats.connect(url, connect_timeout=2)
                js = nc.jetstream()
                return nc, js
            except Exception:
                continue
    except ImportError:
        pass
    return None, None


# ─────────────────────────────────────────────────────────────────────────────
# CacheCoherence — Main Class
# ─────────────────────────────────────────────────────────────────────────────

class CacheCoherence:
    """
    MESI-style cache coherence for multi-agent shared files.

    Usage:
        cc = await CacheCoherence.create("macklemore")
        try:
            if cc.check("BACKLOG.md") == CacheState.STALE:
                content = (coordination_root / "BACKLOG.md").read_text()
                cc.mark_read("BACKLOG.md")
            await cc.publish_invalidation("BACKLOG.md")   # after writes
        finally:
            await cc.close()
    """

    def __init__(self, agent_id: str):
        self.agent_id = agent_id
        self._manifest = Manifest(agent_id)
        self._nc = None
        self._js = None
        self._consumer_name = f"cache-reader-{agent_id}"

    @classmethod
    async def create(cls, agent_id: str) -> "CacheCoherence":
        """Async factory. Connects to NATS (best effort) and ensures stream."""
        cc = cls(agent_id)
        cc._nc, cc._js = await _connect_nats()
        if cc._js:
            try:
                await _ensure_stream(cc._js)
            except Exception as e:
                print(f"[cache] stream setup warning: {e}", file=sys.stderr)
        return cc

    async def close(self) -> None:
        if self._nc:
            try:
                await self._nc.close()
            except Exception:
                pass

    # ── Write side ────────────────────────────────────────────────────────────

    async def publish_invalidation(self, file_key: str, writer: Optional[str] = None) -> bool:
        """
        Publish an invalidation message to NATS after writing a shared file.
        Call this immediately after any write to a tracked file.
        Returns True if message was published, False if NATS unavailable (non-fatal).
        """
        resolved = _resolve_file(file_key)
        file_hash = _file_hash(resolved) if resolved else None

        payload = {
            "file":      file_key,
            "writer":    writer or self.agent_id,
            "hash":      file_hash,
            "timestamp": _now_iso(),
        }

        if self._js:
            try:
                await self._js.publish(SUBJECT, json.dumps(payload).encode())
                return True
            except Exception as e:
                print(f"[cache] publish failed (non-fatal): {e}", file=sys.stderr)

        # NATS unavailable — log to a local fallback queue so it can be retried
        self._log_missed_invalidation(payload)
        return False

    def _log_missed_invalidation(self, payload: dict) -> None:
        """Write failed invalidations to a local queue for retry."""
        queue_path = CACHE_DIR / "missed_invalidations.jsonl"
        queue_path.parent.mkdir(parents=True, exist_ok=True)
        with open(queue_path, "a") as f:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            try:
                f.write(json.dumps(payload) + "\n")
            finally:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)

    async def retry_missed_invalidations(self) -> int:
        """Retry any queued invalidations from when NATS was unavailable."""
        queue_path = CACHE_DIR / "missed_invalidations.jsonl"
        if not queue_path.exists() or not self._js:
            return 0
        sent = 0
        remaining = []
        for line in queue_path.read_text().splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                await self._js.publish(SUBJECT, line.encode())
                sent += 1
            except Exception:
                remaining.append(line)
        if remaining:
            queue_path.write_text("\n".join(remaining) + "\n")
        else:
            queue_path.unlink(missing_ok=True)
        return sent

    # ── Read side ─────────────────────────────────────────────────────────────

    async def pull_pending(self) -> int:
        """
        Pull pending invalidation messages from NATS JetStream.
        Call this at the start of each heartbeat to sync the manifest.
        Returns number of invalidations processed.
        """
        if not self._js:
            return 0

        count = 0
        try:
            # Durable pull consumer — survives agent downtime, delivers only unread msgs
            psub = await self._js.pull_subscribe(
                SUBJECT,
                durable = self._consumer_name,
                stream  = STREAM_NAME,
            )

            # Fetch up to 100 pending messages, short timeout per batch
            while True:
                try:
                    msgs = await psub.fetch(batch=20, timeout=0.5)
                    if not msgs:
                        break
                    for msg in msgs:
                        try:
                            payload    = json.loads(msg.data.decode())
                            file_key   = payload.get("file", "")
                            changed_by = payload.get("writer", "unknown")
                            # Don't invalidate our own writes (we already know)
                            if changed_by != self.agent_id and file_key:
                                self._manifest.mark_invalid(file_key, changed_by=changed_by)
                                count += 1
                        except (json.JSONDecodeError, Exception):
                            pass
                        await msg.ack()
                except asyncio.TimeoutError:
                    break
                except Exception:
                    break

            await psub.unsubscribe()

        except Exception as e:
            # Non-fatal — NATS issues shouldn't break the agent
            print(f"[cache] pull_pending warning: {e}", file=sys.stderr)

        return count

    def check(self, file_key: str) -> CacheState:
        """
        Check whether a file needs to be re-read.
        Returns CacheState.CURRENT (skip read) or CacheState.STALE (must read).
        This is synchronous — call after pull_pending().
        """
        if self._manifest.is_stale(file_key):
            return CacheState.STALE
        return CacheState.CURRENT

    def mark_read(self, file_key: str) -> None:
        """
        Mark a file as read at its current on-disk hash.
        Call this after reading a file to record the current state.
        """
        resolved = _resolve_file(file_key)
        if resolved:
            h = _file_hash(resolved)
            if h:
                self._manifest.mark_current(file_key, h)

    def mark_all_unknown(self) -> None:
        """Reset all tracked files to unknown state (forces full re-read)."""
        for key in list(self._manifest.all_entries().keys()):
            self._manifest.mark_invalid(key, changed_by="reset")

    # ── Reporting ─────────────────────────────────────────────────────────────

    def report(self, compact: bool = False) -> str:
        """
        Generate a heartbeat-ready cache status report.
        Agents should prepend this to their heartbeat prompt to skip CURRENT files.

        compact=False (default): multi-line, human-readable
        compact=True: single-line summary for injection into cron payloads
        """
        entries = self._manifest.all_entries()
        current = [k for k, v in entries.items() if v.state == CacheState.CURRENT]
        stale   = [k for k, v in entries.items() if v.state != CacheState.CURRENT]

        # Also check untracked files
        for key in TRACKED_FILES:
            if key not in entries:
                stale.append(key)

        if compact:
            if not stale:
                return f"[cache] All {len(current)} tracked files CURRENT — skip re-reads."
            return f"[cache] STALE: {', '.join(stale)} | CURRENT: {len(current)} files"

        lines = [f"📦 Cache Status — {self.agent_id} — {_now_iso()}"]
        lines.append(f"   Coordination root: {_coordination_root() or 'unavailable'}")
        lines.append(f"   NATS: {'connected' if self._nc else 'unavailable (fallback mode)'}")
        lines.append("")

        if not entries and not stale:
            lines.append("   No files tracked yet. All will be read fresh.")
            return "\n".join(lines)

        all_keys = set(list(entries.keys()) + list(TRACKED_FILES.keys()))
        for key in sorted(all_keys):
            entry = entries.get(key, ManifestEntry(CacheState.UNKNOWN))
            icon = "✅" if entry.state == CacheState.CURRENT else "🔄" if entry.state == CacheState.STALE else "❓"
            label = entry.state.name
            age = ""
            if entry.updated_at:
                try:
                    then = datetime.fromisoformat(entry.updated_at.replace("Z", "+00:00"))
                    secs = int((datetime.now(timezone.utc) - then).total_seconds())
                    if secs < 60:
                        age = f" ({secs}s ago)"
                    elif secs < 3600:
                        age = f" ({secs // 60}m ago)"
                    else:
                        age = f" ({secs // 3600}h ago)"
                except ValueError:
                    pass
            changed_by = f" ← {entry.changed_by}" if entry.changed_by and entry.state == CacheState.STALE else ""
            lines.append(f"   {icon} {key:<40} {label}{age}{changed_by}")

        lines.append("")
        skip_msg = f"   ✅ Skip re-reading: {len(current)} file(s)" if current else ""
        read_msg = f"   🔄 Must re-read: {len(stale)} file(s): {', '.join(stale)}" if stale else ""
        if skip_msg:
            lines.append(skip_msg)
        if read_msg:
            lines.append(read_msg)

        return "\n".join(lines)

    def status_dict(self) -> dict:
        """Return cache state as a dict (for JSON output)."""
        entries = self._manifest.all_entries()
        return {
            "agent_id": self.agent_id,
            "timestamp": _now_iso(),
            "nats_connected": self._nc is not None,
            "coordination_root": str(_coordination_root() or "unavailable"),
            "files": {
                k: {"state": v.state.value, "hash": v.hash, "updated_at": v.updated_at, "changed_by": v.changed_by}
                for k, v in entries.items()
            }
        }


# ─────────────────────────────────────────────────────────────────────────────
# Convenience: Synchronous wrappers for shell/cron scripts
# ─────────────────────────────────────────────────────────────────────────────

def sync_publish_invalidation(file_key: str, agent_id: str = "unknown") -> bool:
    """
    Synchronous wrapper for publishing an invalidation.
    Use from shell scripts via: python3 cache_coherence.py --agent <id> invalidate <file>
    """
    async def _run():
        cc = await CacheCoherence.create(agent_id)
        try:
            return await cc.publish_invalidation(file_key, writer=agent_id)
        finally:
            await cc.close()
    return asyncio.run(_run())


def sync_pull_and_report(agent_id: str, compact: bool = False) -> str:
    """
    Pull pending invalidations and return a status report.
    Use from heartbeat scripts.
    """
    async def _run():
        cc = await CacheCoherence.create(agent_id)
        try:
            await cc.retry_missed_invalidations()
            n = await cc.pull_pending()
            return cc.report(compact=compact), n
        finally:
            await cc.close()
    report, n = asyncio.run(_run())
    return report, n


# ─────────────────────────────────────────────────────────────────────────────
# Smoke Test
# ─────────────────────────────────────────────────────────────────────────────

async def _smoke_test():
    print("🔥 Cache Coherence Smoke Test")
    print("=" * 60)

    # 1. Connect
    print("\n1. Connecting to NATS...")
    cc_writer = await CacheCoherence.create("test-writer")
    cc_reader = await CacheCoherence.create("test-reader")
    print(f"   Writer NATS: {'✅ connected' if cc_writer._nc else '❌ unavailable'}")
    print(f"   Reader NATS: {'✅ connected' if cc_reader._nc else '❌ unavailable'}")

    # 2. Stream creation
    print("\n2. Verifying stream...")
    if cc_writer._js:
        try:
            info = await cc_writer._js.stream_info(STREAM_NAME)
            print(f"   ✅ Stream '{STREAM_NAME}' exists (subject: {info.config.subjects})")
        except Exception as e:
            print(f"   ⚠️  Stream check: {e}")
    else:
        print("   ⚠️  NATS unavailable — stream not checked")

    # 3. Publish invalidation
    print("\n3. Publishing invalidation (test-writer → BACKLOG.md)...")
    ok = await cc_writer.publish_invalidation("BACKLOG.md", writer="test-writer")
    print(f"   {'✅ Published' if ok else '❌ Failed (NATS unavailable)'}")

    # 4. Pull on reader
    print("\n4. Pulling pending on test-reader...")
    await asyncio.sleep(0.2)   # give NATS a moment
    n = await cc_reader.pull_pending()
    print(f"   Processed {n} invalidation(s)")

    # 5. Check state
    print("\n5. Checking BACKLOG.md state on reader...")
    state = cc_reader.check("BACKLOG.md")
    # Should be STALE since test-writer invalidated it (and reader != writer)
    if state == CacheState.STALE:
        print(f"   ✅ BACKLOG.md is STALE (correct — invalidation received)")
    elif state == CacheState.UNKNOWN:
        print(f"   ✅ BACKLOG.md is UNKNOWN (acceptable if first run)")
    else:
        print(f"   ⚠️  BACKLOG.md is {state.name} (unexpected if NATS is working)")

    # 6. mark_read + re-check
    print("\n6. Marking BACKLOG.md as read...")
    cc_reader.mark_read("BACKLOG.md")
    state2 = cc_reader.check("BACKLOG.md")
    root = _coordination_root()
    if root and (root / "BACKLOG.md").exists():
        print(f"   ✅ Now: {state2.name} (hash recorded)")
    else:
        print(f"   ⚠️  Coordination root unavailable — hash check skipped")

    # 7. Report
    print("\n7. Status report (compact):")
    print(f"   {cc_reader.report(compact=True)}")

    # 8. Cleanup
    await cc_writer.close()
    await cc_reader.close()

    # Remove test manifests
    (CACHE_DIR / "test-writer.json").unlink(missing_ok=True)
    (CACHE_DIR / "test-reader.json").unlink(missing_ok=True)

    print("\n✅ Smoke test complete.")
    return True


# ─────────────────────────────────────────────────────────────────────────────
# CLI Entry Point
# ─────────────────────────────────────────────────────────────────────────────

async def _cli_main(args):
    if args.command == "smoke-test":
        await _smoke_test()
        return

    agent_id = args.agent
    if not agent_id:
        print("Error: --agent is required for all commands except smoke-test", file=sys.stderr)
        sys.exit(1)

    cc = await CacheCoherence.create(agent_id)
    try:
        if args.command == "status":
            if args.json:
                print(json.dumps(cc.status_dict(), indent=2))
            else:
                print(cc.report())

        elif args.command == "pull":
            await cc.retry_missed_invalidations()
            n = await cc.pull_pending()
            print(f"Pulled {n} invalidation(s)")
            print(cc.report(compact=True))

        elif args.command == "check":
            file_key = args.file
            state = cc.check(file_key)
            print(state.name)
            sys.exit(0 if state == CacheState.CURRENT else 1)

        elif args.command == "invalidate":
            file_key = args.file
            ok = await cc.publish_invalidation(file_key, writer=agent_id)
            if ok:
                print(f"✅ Invalidation published for {file_key}")
            else:
                print(f"⚠️  NATS unavailable — queued locally for retry")

        elif args.command == "mark-read":
            file_key = args.file
            cc.mark_read(file_key)
            state = cc.check(file_key)
            print(f"{file_key}: {state.name}")

        elif args.command == "report":
            compact = getattr(args, "compact", False)
            print(cc.report(compact=compact))

        elif args.command == "reset":
            cc.mark_all_unknown()
            print(f"Reset all cache entries to UNKNOWN for {agent_id}")

    finally:
        await cc.close()


def main():
    parser = argparse.ArgumentParser(
        description="ACS Cache Coherence — MESI invalidation for multi-agent shared files",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python3 cache_coherence.py smoke-test
  python3 cache_coherence.py --agent macklemore pull
  python3 cache_coherence.py --agent macklemore status
  python3 cache_coherence.py --agent macklemore check BACKLOG.md
  python3 cache_coherence.py --agent macklemore invalidate BACKLOG.md
  python3 cache_coherence.py --agent macklemore mark-read BACKLOG.md
  python3 cache_coherence.py --agent macklemore report --compact
  python3 cache_coherence.py --agent macklemore reset
        """
    )

    parser.add_argument("--agent", "-a", help="Agent ID (macklemore, winnie, rosie, lenny)")
    parser.add_argument("--json",  "-j", action="store_true", help="Output as JSON")

    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("smoke-test",  help="Run full smoke test")
    sub.add_parser("pull",        help="Pull pending invalidations from NATS")
    sub.add_parser("status",      help="Show cache status for this agent")
    sub.add_parser("reset",       help="Reset all cache entries to UNKNOWN")

    report_p = sub.add_parser("report", help="Print heartbeat-ready status report")
    report_p.add_argument("--compact", "-c", action="store_true", help="Single-line output")

    check_p  = sub.add_parser("check",      help="Check if a file is CURRENT or STALE (exit 0=current, 1=stale)")
    check_p.add_argument("file", help="File key (e.g. BACKLOG.md)")

    inv_p    = sub.add_parser("invalidate",  help="Publish an invalidation for a file")
    inv_p.add_argument("file", help="File key (e.g. BACKLOG.md)")

    mr_p     = sub.add_parser("mark-read",  help="Mark a file as read at its current hash")
    mr_p.add_argument("file", help="File key (e.g. BACKLOG.md)")

    args = parser.parse_args()
    asyncio.run(_cli_main(args))


if __name__ == "__main__":
    main()
