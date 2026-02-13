"""memU wrapper (Postgres+pgvector backend).

Goal: provide a thin, stable interface we can call from agents/heartbeats without
binding the rest of the codebase to memU internals.

This file is intentionally minimal; we can expand after we confirm DB + basic
memorize/retrieve works.

ENV:
  MEMU_DATABASE_URL=postgresql://user:pass@host:5432/memu
  OPENROUTER_API_KEY=...

NOTE: Requires `pip install memu` once we’re ready to wire it in.
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional


def get_database_url() -> str:
    url = os.getenv("MEMU_DATABASE_URL")
    if not url:
        # default local dev
        url = "postgresql://memu:memu@127.0.0.1:5432/memu"
    return url


async def memorize_text(*, user_id: str, text: str, metadata: Optional[Dict[str, Any]] = None) -> Any:
    """Store a text memory."""
    from memu import MemUService  # type: ignore

    service = MemUService(
        llm_profiles={
            "default": {
                "provider": "openrouter",
                "client_backend": "httpx",
                "base_url": "https://openrouter.ai",
                "api_key": os.getenv("OPENROUTER_API_KEY"),
                # keep conservative defaults; can tune later
                "chat_model": os.getenv("MEMU_CHAT_MODEL", "anthropic/claude-sonnet-4"),
                "embed_model": os.getenv("MEMU_EMBED_MODEL", "openai/text-embedding-3-small"),
            }
        },
        database_config={
            "metadata_store": {
                "provider": "postgres",
                "connection_string": get_database_url(),
            }
        },
    )

    return await service.memorize(
        modality="text",
        user={"user_id": user_id},
        content={"text": text},
        metadata=metadata or {},
    )


async def retrieve(*, user_id: str, query: str, k: int = 8) -> List[Dict[str, Any]]:
    """Retrieve memories relevant to query."""
    from memu import MemUService  # type: ignore

    service = MemUService(
        llm_profiles={
            "default": {
                "provider": "openrouter",
                "client_backend": "httpx",
                "base_url": "https://openrouter.ai",
                "api_key": os.getenv("OPENROUTER_API_KEY"),
                "chat_model": os.getenv("MEMU_CHAT_MODEL", "anthropic/claude-sonnet-4"),
                "embed_model": os.getenv("MEMU_EMBED_MODEL", "openai/text-embedding-3-small"),
            }
        },
        database_config={
            "metadata_store": {
                "provider": "postgres",
                "connection_string": get_database_url(),
            }
        },
    )

    res = await service.retrieve(
        queries=[{"role": "user", "content": {"text": query}}],
        where={"user_id": user_id},
        method=os.getenv("MEMU_RETRIEVE_METHOD", "rag"),
        top_k=k,
    )

    # memU return shape can vary; we normalize to list-of-dicts
    return res.get("items", res)  # type: ignore
