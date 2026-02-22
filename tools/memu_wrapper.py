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

import os
from typing import Any, Dict, List, Optional


def get_base_url() -> str:
    base = os.getenv("MEMU_BASE_URL")
    if not base:
        base = "https://api-production-86f5.up.railway.app"
    return base.rstrip("/")


def get_api_key() -> str:
    key = os.getenv("MEMU_API_KEY")
    if not key:
        raise RuntimeError("MEMU_API_KEY is not set")
    return key

async def memorize_text(*, user_id: str, text: str, metadata: Optional[Dict[str, Any]] = None) -> Any:
    """Store a text memory via JiraFlow HTTPS endpoint (local-safe)."""
    import httpx

    url = f"{get_base_url()}/api/v1/memu/upsert"
    key = get_api_key()
    headers = {"x-memu-key": key, "x-api-key": key}
    payload = {"content": text, "metadata": {**(metadata or {}), "user_id": user_id}}

    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.post(url, json=payload, headers=headers)
        r.raise_for_status()
        return r.json()


async def retrieve(*, user_id: str, query: str, k: int = 8, agent_id: str = None) -> List[Dict[str, Any]]:
    """Retrieve memories via text search (no embeddings needed)."""
    import httpx

    url = f"{get_base_url()}/api/v1/memu/search-text"
    key = get_api_key()
    headers = {"x-memu-key": key, "x-api-key": key}
    payload: Dict[str, Any] = {"query": query, "k": k}
    if agent_id:
        payload["agent_id"] = agent_id

    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.post(url, json=payload, headers=headers)
        r.raise_for_status()
        data = r.json()

    return data.get("results", [])
