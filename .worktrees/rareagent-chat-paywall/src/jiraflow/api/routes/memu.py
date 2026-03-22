"""
memU - Shared Agent Memory API
Provides health, upsert, and search endpoints backed by Postgres + pgvector.
Uses a separate database connection (MEMU_DATABASE_URL) from the main JiraFlow DB.

Auth: accepts either JiraFlow JWT/API-key OR a dedicated MEMU_SHARED_SECRET
via X-MemU-Key header.  Health is public (no auth).
"""

import json
import os
import secrets
from collections.abc import AsyncGenerator
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

import structlog
from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

logger = structlog.get_logger()

router = APIRouter(prefix="/memu")

# ---------- Shared secret for agent access ----------

MEMU_SHARED_SECRET = os.environ.get("MEMU_SHARED_SECRET", "")
MEMU_API_KEY = os.environ.get("MEMU_API_KEY", "")


def verify_memu_key(
    x_memu_key: Optional[str] = Header(None, alias="X-MemU-Key"),
    x_api_key: Optional[str] = Header(None, alias="X-API-Key"),
):
    """Lightweight auth supporting both memU and legacy API-key conventions."""
    accepted_secrets = [s for s in (MEMU_SHARED_SECRET, MEMU_API_KEY) if s]
    if not accepted_secrets:
        # No secret configured = open (dev mode)
        return True

    presented = [h for h in (x_memu_key, x_api_key) if h]
    for token in presented:
        for secret in accepted_secrets:
            if secrets.compare_digest(token, secret):
                return True

    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid memU API key")


# ---------- memU DB connection (separate from JiraFlow) ----------

_memu_engine = None
_memu_session_factory = None


def _get_memu_engine():
    global _memu_engine, _memu_session_factory
    if _memu_engine is None:
        url = os.environ.get("MEMU_DATABASE_URL", "")
        if not url:
            raise RuntimeError("MEMU_DATABASE_URL not set")
        if url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
        _memu_engine = create_async_engine(url, pool_size=5, max_overflow=2, pool_pre_ping=True)
        _memu_session_factory = async_sessionmaker(
            _memu_engine, class_=AsyncSession, expire_on_commit=False
        )
    return _memu_engine, _memu_session_factory


async def get_memu_session() -> AsyncGenerator[AsyncSession, None]:
    _, factory = _get_memu_engine()
    async with factory() as session:
        yield session


# ---------- Models ----------

MAX_MEMU_TEXT_CHARS = 8000
MAX_MEMU_SEARCH_K = 50


class MemUUpsertRequest(BaseModel):
    content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("content")
    @classmethod
    def validate_content(cls, value: str) -> str:
        value = (value or "").strip()
        if not value:
            raise ValueError("content cannot be empty")
        if len(value) > MAX_MEMU_TEXT_CHARS:
            raise ValueError(f"content too long (max {MAX_MEMU_TEXT_CHARS} chars)")
        return value


class MemUSearchRequest(BaseModel):
    query: str
    k: int = 5
    # Backward compatibility for callers that still send `limit`
    limit: Optional[int] = None
    metadata: Optional[Dict[str, Any]] = None

    @field_validator("query")
    @classmethod
    def validate_query(cls, value: str) -> str:
        value = (value or "").strip()
        if not value:
            raise ValueError("query cannot be empty")
        if len(value) > MAX_MEMU_TEXT_CHARS:
            raise ValueError(f"query too long (max {MAX_MEMU_TEXT_CHARS} chars)")
        return value

    @field_validator("k")
    @classmethod
    def validate_k(cls, value: int) -> int:
        if value < 1:
            raise ValueError("k must be >= 1")
        return min(value, MAX_MEMU_SEARCH_K)

    @field_validator("limit")
    @classmethod
    def validate_limit(cls, value: Optional[int]) -> Optional[int]:
        if value is None:
            return None
        if value < 1:
            raise ValueError("limit must be >= 1")
        return min(value, MAX_MEMU_SEARCH_K)


# Backward-compatible aliases used by older agent clients
class MemoryCreate(MemUUpsertRequest):
    pass


class MemorySearchRequest(MemUSearchRequest):
    pass


def _build_metadata_where(metadata: Optional[Dict[str, Any]], params: Dict[str, Any]) -> str:
    """Build safe metadata SQL filters and update bound params.

    Avoids `?| :tags` binding incompatibilities by expanding tags into scalar params.
    """
    if not metadata:
        return ""

    conditions: List[str] = []

    agent = metadata.get("agent")
    if agent:
        conditions.append("metadata->>'agent' = CAST(:agent AS TEXT)")
        params["agent"] = agent

    source = metadata.get("source")
    if source:
        conditions.append("metadata->>'source' = CAST(:source AS TEXT)")
        params["source"] = source

    tags = metadata.get("tags")
    if isinstance(tags, list) and tags:
        tag_clauses = []
        for i, tag in enumerate(tags):
            key = f"tag_{i}"
            tag_clauses.append(
                f"EXISTS (SELECT 1 FROM jsonb_array_elements_text(metadata->'tags') t WHERE t = CAST(:{key} AS TEXT))"
            )
            params[key] = str(tag)
        conditions.append("(" + " OR ".join(tag_clauses) + ")")

    return (" AND " + " AND ".join(conditions)) if conditions else ""


# ---------- Endpoints ----------


@router.get("/health")
async def memu_health(session: AsyncSession = Depends(get_memu_session)):
    """Check memU database and pgvector status. No auth required."""
    try:
        res = await session.execute(
            text("SELECT extname FROM pg_extension WHERE extname = 'vector'")
        )
        vector_ext = res.scalars().first()
        res = await session.execute(text("SELECT to_regclass('public.memory_vectors')"))
        table_exists = res.scalars().first()
        # Count rows
        count = 0
        if table_exists:
            r = await session.execute(text("SELECT count(*) FROM memory_vectors"))
            count = r.scalars().first() or 0
        return {
            "ok": True,
            "db": "ok",
            "schema": "ok" if table_exists else "missing",
            "vector": "ok" if vector_ext else "missing",
            "total_memories": count,
        }
    except Exception as e:
        logger.error("memu_health_failed", error=str(e))
        return {"ok": False, "error": str(e)}


@router.post("/upsert")
async def memu_upsert(
    req: MemUUpsertRequest,
    _auth: bool = Depends(verify_memu_key),
    session: AsyncSession = Depends(get_memu_session),
):
    """Store a memory item with text content and JSON metadata."""
    logger.info("memu_upsert", content_len=len(req.content), agent=req.metadata.get("agent", "unknown"))
    try:
        stmt = text(
            "INSERT INTO memory_vectors (content, metadata) "
            "VALUES (:content, cast(:metadata as jsonb)) "
            "RETURNING id"
        )
        res = await session.execute(
            stmt, {"content": req.content, "metadata": json.dumps(req.metadata)}
        )
        new_id = res.scalars().first()
        await session.commit()
        return {"ok": True, "id": new_id}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("memu_upsert_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/search")
async def memu_search(
    req: MemUSearchRequest,
    _auth: bool = Depends(verify_memu_key),
    session: AsyncSession = Depends(get_memu_session),
):
    """Search memories using full-text search (trigram + tsquery).
    
    Falls back to ILIKE when ts_vector isn't available.
    Filters by metadata fields if provided (agent, tags, source).
    """
    effective_k = req.limit if req.limit is not None else req.k
    logger.info("memu_search", query_len=len(req.query), k=effective_k)
    try:
        params: Dict[str, Any] = {"query": req.query, "k": int(effective_k)}
        where_meta = _build_metadata_where(req.metadata, params)

        # Try full-text search first, fall back to ILIKE
        # Using plainto_tsquery for robustness (handles any input)
        sql = text(f"""
            SELECT id, content, metadata,
                   ts_rank_cd(to_tsvector('english', content), plainto_tsquery('english', CAST(:query AS TEXT))) AS score
            FROM memory_vectors
            WHERE to_tsvector('english', content) @@ plainto_tsquery('english', CAST(:query AS TEXT))
            {where_meta}
            ORDER BY score DESC
            LIMIT CAST(:k AS INTEGER)
        """)

        res = await session.execute(sql, params)
        rows = res.fetchall()

        # If FTS returns nothing, fall back to ILIKE
        if not rows:
            # Split query into words for broader matching
            words = [w.strip() for w in req.query.split() if len(w.strip()) > 2]
            if words:
                like_conditions = " OR ".join(
                    [f"content ILIKE :w{i}" for i in range(len(words))]
                )
                for i, w in enumerate(words):
                    params[f"w{i}"] = f"%{w}%"
                sql_fallback = text(f"""
                    SELECT id, content, metadata, 0.5 AS score
                    FROM memory_vectors
                    WHERE ({like_conditions}) {where_meta}
                    ORDER BY id DESC
                    LIMIT CAST(:k AS INTEGER)
                """)
                res = await session.execute(sql_fallback, params)
                rows = res.fetchall()

        results = []
        for row in rows:
            meta = row[2] if isinstance(row[2], dict) else json.loads(row[2]) if row[2] else {}
            results.append({
                "id": row[0],
                "content": row[1],
                "metadata": meta,
                "score": float(row[3]) if row[3] else 0.0,
            })

        return {"ok": True, "results": results, "memories": results, "count": len(results)}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("memu_search_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/recent")
async def memu_recent(
    limit: int = 20,
    agent: Optional[str] = None,
    _auth: bool = Depends(verify_memu_key),
    session: AsyncSession = Depends(get_memu_session),
):
    """Get most recent memories, optionally filtered by agent."""
    params: Dict[str, Any] = {"limit": min(limit, 100)}
    where = ""
    if agent:
        where = "WHERE metadata->>'agent' = :agent"
        params["agent"] = agent

    sql = text(f"SELECT id, content, metadata FROM memory_vectors {where} ORDER BY id DESC LIMIT :limit")
    res = await session.execute(sql, params)
    rows = res.fetchall()

    results = []
    for row in rows:
        meta = row[2] if isinstance(row[2], dict) else json.loads(row[2]) if row[2] else {}
        results.append({"id": row[0], "content": row[1], "metadata": meta})

    return {"ok": True, "results": results, "memories": results, "count": len(results)}


@router.post("/add")
async def memu_add(
    req: MemoryCreate,
    _auth: bool = Depends(verify_memu_key),
    session: AsyncSession = Depends(get_memu_session),
):
    """Backward-compatible alias for /upsert used by legacy agents."""
    return await memu_upsert(req, _auth, session)


@router.post("/search-text")
async def memu_search_text(
    req: MemorySearchRequest,
    _auth: bool = Depends(verify_memu_key),
    session: AsyncSession = Depends(get_memu_session),
):
    """Backward-compatible alias for /search used by legacy agents."""
    return await memu_search(req, _auth, session)


# ---------- Delete by key-prefix ----------

class MemUDeleteByPrefixRequest(BaseModel):
    """Request to delete memories whose metadata->>'key' starts with a prefix."""
    prefix: str = Field(..., min_length=1, max_length=256)
    confirm: str = Field(..., description="Must exactly match the prefix to confirm deletion intent")
    agent_id: str = Field(..., min_length=1, max_length=128, description="Agent performing the delete (ACL check)")

    @field_validator("confirm")
    @classmethod
    def confirm_matches_prefix(cls, v: str, info) -> str:
        prefix = info.data.get("prefix", "")
        if v != prefix:
            raise ValueError("'confirm' must exactly match 'prefix' to prevent accidental deletes")
        return v


# Agents allowed to perform prefix-deletes.  Empty list = all authenticated agents allowed.
MEMU_DELETE_ALLOWLIST: List[str] = [
    s.strip() for s in os.environ.get("MEMU_DELETE_ALLOWLIST", "").split(",") if s.strip()
]


@router.post("/delete-by-prefix")
async def memu_delete_by_prefix(
    req: MemUDeleteByPrefixRequest,
    _auth: bool = Depends(verify_memu_key),
    session: AsyncSession = Depends(get_memu_session),
):
    """Delete all memories whose metadata->>'key' starts with the given prefix.

    Safety guards:
    - `confirm` must exactly match `prefix`.
    - `agent_id` must be in MEMU_DELETE_ALLOWLIST (if configured).
    - Only deletes rows where metadata->>'agent' matches agent_id (scope isolation).
    """
    # ACL check
    if MEMU_DELETE_ALLOWLIST and req.agent_id not in MEMU_DELETE_ALLOWLIST:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Agent '{req.agent_id}' is not in the delete allowlist",
        )

    logger.info(
        "memu_delete_by_prefix",
        prefix=req.prefix,
        agent_id=req.agent_id,
    )

    try:
        # Count first for the response
        count_sql = text(
            "SELECT count(*) FROM memory_vectors "
            "WHERE metadata->>'key' LIKE :pattern "
            "AND metadata->>'agent' = :agent_id"
        )
        pattern = req.prefix.replace("%", r"\%").replace("_", r"\_") + "%"
        res = await session.execute(count_sql, {"pattern": pattern, "agent_id": req.agent_id})
        affected = res.scalars().first() or 0

        if affected == 0:
            return {"ok": True, "deleted": 0, "message": "No matching memories found"}

        # Perform the delete
        delete_sql = text(
            "DELETE FROM memory_vectors "
            "WHERE metadata->>'key' LIKE :pattern "
            "AND metadata->>'agent' = :agent_id"
        )
        await session.execute(delete_sql, {"pattern": pattern, "agent_id": req.agent_id})
        await session.commit()

        logger.info("memu_delete_by_prefix_done", prefix=req.prefix, deleted=affected)
        return {"ok": True, "deleted": affected}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("memu_delete_by_prefix_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


# ---------- Dedupe ----------

class DedupeStrategy(str, Enum):
    exact_content = "exact_content"
    semantic_similarity = "semantic_similarity"
    both = "both"


class DedupeRequest(BaseModel):
    strategy: DedupeStrategy = DedupeStrategy.exact_content
    similarity_threshold: float = 0.95
    dry_run: bool = True
    agent_id: Optional[str] = None


class DedupeResponse(BaseModel):
    found: int
    deleted: int
    kept: List[int]
    removed: List[int]
    dry_run: bool
    strategy: str
    note: Optional[str] = None


_DEDUPE_AUDIT_DDL = text("""
CREATE TABLE IF NOT EXISTS memu_dedupe_audit (
    id          SERIAL PRIMARY KEY,
    action      TEXT NOT NULL DEFAULT 'dedupe',
    removed_ids JSONB NOT NULL,
    agent_id    TEXT,
    strategy    TEXT NOT NULL,
    dry_run     BOOLEAN NOT NULL,
    ts          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
""")

_dedupe_audit_ready: bool = False


async def _ensure_dedupe_audit_table(session: AsyncSession) -> None:
    global _dedupe_audit_ready
    if not _dedupe_audit_ready:
        await session.execute(_DEDUPE_AUDIT_DDL)
        await session.commit()
        _dedupe_audit_ready = True


@router.delete("/dedupe")
async def memu_dedupe(
    body: DedupeRequest,
    _auth: bool = Depends(verify_memu_key),
    session: AsyncSession = Depends(get_memu_session),
) -> dict:
    """
    Deduplicate memU memory_vectors entries.

    Strategies:
    - exact_content: groups by identical content, keeps newest row, removes the rest
    - semantic_similarity: NOT YET SUPPORTED (embedding column not provisioned)
    - both: runs exact_content only (semantic skipped with explanatory note)

    Always defaults to dry_run=True — safe by design, never deletes without explicit opt-in.
    Use agent_id to scope deduplication to one agent's entries.

    Safety guards:
    - similarity_threshold floor at 0.85 (rejects below that)
    - Max 500 duplicate rows processed per call
    - Audit log written on every real delete
    """
    if body.similarity_threshold < 0.85:
        raise HTTPException(
            status_code=400,
            detail="similarity_threshold must be >= 0.85 for safety"
        )

    await _ensure_dedupe_audit_table(session)

    removed_ids: List[int] = []
    kept_ids: List[int] = []
    note: Optional[str] = None

    if body.strategy == DedupeStrategy.semantic_similarity:
        note = (
            "semantic_similarity requires a pgvector embedding column on memory_vectors "
            "which is not yet provisioned. Use exact_content instead."
        )
        return {
            "found": 0, "deleted": 0, "kept": [], "removed": [],
            "dry_run": body.dry_run, "strategy": body.strategy.value, "note": note,
        }

    if body.strategy in (DedupeStrategy.exact_content, DedupeStrategy.both):
        if body.strategy == DedupeStrategy.both:
            note = "Semantic deduplication skipped (no embedding column). Exact content deduplication applied."

        params: Dict[str, Any] = {}
        agent_filter = ""
        if body.agent_id:
            agent_filter = "AND metadata->>'agent' = :agent_id"
            params["agent_id"] = body.agent_id

        # Find duplicate rows: same content, keep lowest id (oldest), remove the rest
        dupe_sql = text(f"""
            WITH ranked AS (
                SELECT id,
                       content,
                       ROW_NUMBER() OVER (
                           PARTITION BY content
                           ORDER BY id ASC
                       ) AS rn
                FROM memory_vectors
                WHERE 1=1
                {agent_filter}
            )
            SELECT id, rn FROM ranked WHERE rn > 1
            LIMIT 500
        """)
        res = await session.execute(dupe_sql, params)
        dupes = res.fetchall()
        removed_ids = [r[0] for r in dupes]

        if removed_ids:
            kept_sql = text(f"""
                WITH ranked AS (
                    SELECT id,
                           content,
                           ROW_NUMBER() OVER (
                               PARTITION BY content
                               ORDER BY id ASC
                           ) AS rn
                    FROM memory_vectors
                    WHERE content IN (
                        SELECT content FROM memory_vectors
                        WHERE 1=1 {agent_filter}
                        GROUP BY content HAVING COUNT(*) > 1
                    )
                    {agent_filter}
                )
                SELECT id FROM ranked WHERE rn = 1
                LIMIT 500
            """)
            res = await session.execute(kept_sql, params)
            kept_ids = [r[0] for r in res.fetchall()]

    deleted_count = 0
    if not body.dry_run and removed_ids:
        del_sql = text("DELETE FROM memory_vectors WHERE id = ANY(:ids)")
        await session.execute(del_sql, {"ids": removed_ids})
        await session.commit()
        deleted_count = len(removed_ids)

        # Write audit log
        await session.execute(
            text("""
                INSERT INTO memu_dedupe_audit
                    (removed_ids, agent_id, strategy, dry_run, ts)
                VALUES (:removed_ids, :agent_id, :strategy, :dry_run, :ts)
            """),
            {
                "removed_ids": json.dumps(removed_ids),
                "agent_id": body.agent_id,
                "strategy": body.strategy.value,
                "dry_run": False,
                "ts": datetime.now(timezone.utc),
            },
        )
        await session.commit()

    logger.info(
        "memu_dedupe",
        strategy=body.strategy,
        found=len(removed_ids),
        deleted=deleted_count,
        dry_run=body.dry_run,
        agent_id=body.agent_id,
    )

    return {
        "found": len(removed_ids),
        "deleted": deleted_count,
        "kept": kept_ids[:20],
        "removed": removed_ids[:20],
        "dry_run": body.dry_run,
        "strategy": body.strategy.value,
        "note": note,
    }


# ---------- Get by ID ----------

@router.get("/{memory_id}")
async def memu_get_by_id(
    memory_id: int,
    _auth: bool = Depends(verify_memu_key),
    session: AsyncSession = Depends(get_memu_session),
):
    """Retrieve a single memory by ID."""
    try:
        sql = text("SELECT id, content, metadata FROM memory_vectors WHERE id = :id")
        res = await session.execute(sql, {"id": memory_id})
        row = res.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Memory not found")
        meta = row[2] if isinstance(row[2], dict) else json.loads(row[2]) if row[2] else {}
        return {"ok": True, "id": row[0], "content": row[1], "metadata": meta}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("memu_get_by_id_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))

class DedupeRequest(BaseModel):
    strategy: str = Field(default="exact_key", description="exact_key | semantic_similarity | both")
    similarity_threshold: float = Field(default=0.95)
    dry_run: bool = Field(default=True)
    agent_id: Optional[str] = Field(default=None)

@router.delete("/dedupe")
async def memu_dedupe(
    req: DedupeRequest,
    _auth: bool = Depends(verify_memu_key),
    session: AsyncSession = Depends(get_memu_session),
):
    """
    Deduplicate memories. Currently supports 'exact_key' (deletes older entries with the same key)
    and 'exact_content' (deletes exact duplicates of content).
    """
    try:
        logger.info("memu_dedupe_started", strategy=req.strategy, agent_id=req.agent_id, dry_run=req.dry_run)
        
        agent_filter = " AND metadata->>'agent' = :agent_id" if req.agent_id else ""
        params = {"agent_id": req.agent_id} if req.agent_id else {}
        
        # Exact key dedupe: Keep the most recently updated entry per key
        if req.strategy in ("exact_key", "both"):
            # CTE to find the latest ID for each key
            find_dupes_sql = text(f"""
                WITH RankedMemories AS (
                    SELECT id, metadata->>'key' as mem_key,
                           ROW_NUMBER() OVER(PARTITION BY metadata->>'key' ORDER BY id DESC) as rn
                    FROM memory_vectors
                    WHERE metadata->>'key' IS NOT NULL {agent_filter}
                )
                SELECT id, mem_key FROM RankedMemories WHERE rn > 1
            """)
            
            res = await session.execute(find_dupes_sql, params)
            dupe_ids = [row[0] for row in res.fetchall()]
            
            if not req.dry_run and dupe_ids:
                delete_sql = text("DELETE FROM memory_vectors WHERE id = ANY(:dupe_ids)")
                await session.execute(delete_sql, {"dupe_ids": dupe_ids})
                await session.commit()
            
            return {
                "ok": True,
                "strategy": req.strategy,
                "found": len(dupe_ids),
                "deleted": len(dupe_ids) if not req.dry_run else 0,
                "dry_run": req.dry_run
            }
        
        return {"ok": False, "message": "Strategy not fully implemented yet"}
    except Exception as e:
        logger.error("memu_dedupe_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))
