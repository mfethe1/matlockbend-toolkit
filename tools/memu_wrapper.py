"""memU wrapper (Postgres+pgvector backend).

Goal: provide a thin, stable interface we can call from agents/heartbeats without
binding the rest of the codebase to memU internals.

This file is intentionally minimal; we can expand after we confirm DB + basic
memorize/retrieve works.

ENV:
  # Local agents should use HTTP endpoints only.
  MEMU_BASE_URL=https://api-production-86f5.up.railway.app
  MEMU_API_KEY=...
  OPENROUTER_API_KEY=...

NOTE: This wrapper intentionally uses HTTPS to avoid Railway private DNS. It does not require the memu python package.
"""

from __future__ import annotations

import asyncio
import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional


def get_base_url() -> str:
    base = os.getenv("MEMU_BASE_URL")
    if not base:
        base = "https://api-production-86f5.up.railway.app"
    return base.rstrip("/")


def get_api_key() -> str:
    key = os.getenv("MEMU_API_KEY")
    if not key:
        # Fallback to local secrets file for self-healing in cron/agent contexts
        secret_path = Path.home() / ".openclaw" / "secrets" / "memu_api_key"
        if secret_path.exists():
            key = secret_path.read_text().strip()
    
    if not key:
        raise RuntimeError("MEMU_API_KEY is not set and ~/.openclaw/secrets/memu_api_key is missing")
    return key


def _cache_path() -> Path:
    return Path(__file__).with_name("memu_search_cache.json")


def _cache_key(query: str, *, user_id: str, agent_id: Optional[str]) -> str:
    return f"{user_id}::{agent_id or '*'}::{query.lower()}"


def _load_cache(query: str, k: int, *, user_id: str, agent_id: Optional[str], ttl_seconds: int = 21600) -> List[Dict[str, Any]]:
    p = _cache_path()
    if not p.exists():
        return []
    try:
        data = json.loads(p.read_text())
    except Exception:
        return []
    rec = data.get(_cache_key(query, user_id=user_id, agent_id=agent_id))
    if not rec:
        return []
    if time.time() - float(rec.get("ts", 0)) > ttl_seconds:
        return []
    return list(rec.get("results", []))[:k]


def _save_cache(query: str, results: List[Dict[str, Any]], *, user_id: str, agent_id: Optional[str]) -> None:
    p = _cache_path()
    try:
        data = json.loads(p.read_text()) if p.exists() else {}
    except Exception:
        data = {}
    data[_cache_key(query, user_id=user_id, agent_id=agent_id)] = {"ts": time.time(), "results": results[:25]}
    p.write_text(json.dumps(data))


def _pending_writes_path() -> Path:
    return Path(__file__).with_name("memu_pending_writes.jsonl")


def _queue_pending_write(payload: Dict[str, Any], reason: str) -> None:
    rec = {"ts": time.time(), "reason": reason, "payload": payload}
    with _pending_writes_path().open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")


async def flush_pending_writes(*, dry_run: bool = False) -> Dict[str, Any]:
    """Replay queued writes that failed earlier. Returns counts of success/fail/remaining."""
    import httpx

    p = _pending_writes_path()
    if not p.exists() or p.stat().st_size == 0:
        return {"total": 0, "success": 0, "failed": 0}

    lines = p.read_text().strip().splitlines()
    remaining = []
    success = 0

    if dry_run:
        return {"total": len(lines), "success": 0, "failed": 0, "dry_run": True}

    try:
        key = get_api_key()
    except RuntimeError:
        return {"total": len(lines), "success": 0, "failed": len(lines), "error": "MEMU_API_KEY not set"}
    headers = {"x-memu-key": key, "x-api-key": key}

    async with httpx.AsyncClient(timeout=15) as client:
        for line in lines:
            try:
                rec = json.loads(line)
            except Exception:
                continue
            payload = rec.get("payload", {})
            ok = False
            for attempt in range(3):
                r = await client.post(f"{get_base_url()}/api/v1/memu/upsert", json=payload, headers=headers)
                if r.status_code == 200:
                    ok = True
                    break
                if r.status_code in {429, 500, 502, 503, 504}:
                    await asyncio.sleep(1.0 * (attempt + 1))
                    continue
                break  # non-retryable error, keep in queue
            if ok:
                success += 1
            else:
                remaining.append(line)

    # Rewrite file with only failed items
    if remaining:
        p.write_text("\n".join(remaining) + "\n")
    else:
        p.write_text("")

    return {"total": len(lines), "success": success, "failed": len(remaining)}


async def memorize_text(*, user_id: str, text: str, metadata: Optional[Dict[str, Any]] = None) -> Any:
    """Store a text memory with retry/fallback and local queue on rate-limit.

    Primary path: /upsert
    Fallback path: /add
    Degrade path: local queue file for async replay by ops jobs
    """
    import httpx

    key = get_api_key()
    headers = {"x-memu-key": key, "x-api-key": key}
    payload = {"content": text, "metadata": {**(metadata or {}), "user_id": user_id}}

    async with httpx.AsyncClient(timeout=15) as client:
        # Primary: /upsert with retry on transient/rate-limit.
        for attempt in range(3):
            r = await client.post(f"{get_base_url()}/api/v1/memu/upsert", json=payload, headers=headers)
            if r.status_code == 200:
                return r.json()
            if r.status_code in {429, 500, 502, 503, 504}:
                await asyncio.sleep(0.8 * (attempt + 1))
                continue
            r.raise_for_status()

        # Fallback: /add can succeed on deployments where /upsert is constrained.
        r2 = await client.post(f"{get_base_url()}/api/v1/memu/add", json=payload, headers=headers)
        if r2.status_code == 200:
            return r2.json()
        if r2.status_code not in {429, 500, 502, 503, 504}:
            r2.raise_for_status()

    # Last-resort durability: queue write locally instead of dropping it.
    _queue_pending_write(payload, reason=f"http_{r2.status_code}")
    return {"ok": False, "queued": True, "reason": f"http_{r2.status_code}"}


async def retrieve(*, user_id: str, query: str, k: int = 8, agent_id: str = None) -> List[Dict[str, Any]]:
    """Retrieve memories with resilience to partial endpoint failures.

    Primary path: /search (currently healthiest endpoint in production)
    Fallback path: /search-text (when available)
    Last resort: /recent + local substring ranking, then cache
    """
    import httpx

    key = get_api_key()
    headers = {"x-memu-key": key, "x-api-key": key}
    payload: Dict[str, Any] = {"query": query, "k": k, "limit": k, "user_id": user_id}
    if agent_id:
        payload["agent_id"] = agent_id

    async with httpx.AsyncClient(timeout=15) as client:
        # Primary: /search (vector/hybrid) with retries.
        for attempt in range(3):
            r = await client.post(f"{get_base_url()}/api/v1/memu/search", json=payload, headers=headers)
            if r.status_code == 200:
                results = r.json().get("results", [])
                if results:
                    _save_cache(query, results, user_id=user_id, agent_id=agent_id)
                return results
            if r.status_code in {429, 500, 502, 503, 504}:
                await asyncio.sleep(0.8 * (attempt + 1))
                continue
            r.raise_for_status()

        # Fallback 1: /search-text for deployments where text rank is healthy.
        r2 = await client.post(f"{get_base_url()}/api/v1/memu/search-text", json=payload, headers=headers)
        if r2.status_code == 200:
            results = r2.json().get("results", [])
            if results:
                _save_cache(query, results, user_id=user_id, agent_id=agent_id)
            return results
        if r2.status_code not in {429, 500, 502, 503, 504}:
            r2.raise_for_status()

        # Fallback 2: recent-feed endpoint + local substring ranking.
        params = {"limit": 500}
        if agent_id:
            params["agent"] = agent_id
        r3 = await client.get(f"{get_base_url()}/api/v1/memu/recent", params=params, headers=headers)
        if r3.status_code != 200:
            return _load_cache(query, k, user_id=user_id, agent_id=agent_id)

        items = r3.json().get("results", [])
        q = query.lower()
        out = [m for m in items if q in f"{m.get('content', '')}".lower()]
        if out:
            _save_cache(query, out, user_id=user_id, agent_id=agent_id)
            return out[:k]
        return _load_cache(query, k, user_id=user_id, agent_id=agent_id)
