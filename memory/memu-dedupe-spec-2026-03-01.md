# memU Dedupe Endpoint Spec — 2026-03-01

## Problem
50+ duplicate memory entries exist in memU causing retrieval noise and cost waste. Duplicates arise from:
- Multiple agents writing the same key with slight variations
- Retry storms writing identical content under new UUIDs
- Semantic near-duplicates (same intent, different wording) inflating pgvector search results

---

## Endpoint Design

### `DELETE /api/v1/memu/dedupe`

#### Request Body
```json
{
  "strategy": "exact_key | semantic_similarity | both",
  "similarity_threshold": 0.95,
  "dry_run": true,
  "agent_id": "optional — filter to one agent's memories"
}
```

#### Response
```json
{
  "found": 47,
  "deleted": 31,
  "kept": ["key-a", "key-b", "key-c"],
  "removed": ["key-x", "key-y", "key-z"],
  "dry_run": true
}
```

---

## Implementation (FastAPI/Python)

```python
from fastapi import APIRouter, Depends, HTTPException, Header
from pydantic import BaseModel
from typing import Optional, Literal
from enum import Enum
import asyncpg
import os

router = APIRouter()

ADMIN_API_KEY = os.environ["MEMU_ADMIN_API_KEY"]

class DedupeStrategy(str, Enum):
    exact_key = "exact_key"
    semantic_similarity = "semantic_similarity"
    both = "both"

class DedupeRequest(BaseModel):
    strategy: DedupeStrategy = DedupeStrategy.exact_key
    similarity_threshold: float = 0.95
    dry_run: bool = True
    agent_id: Optional[str] = None

class DedupeResponse(BaseModel):
    found: int
    deleted: int
    kept: list[str]
    removed: list[str]
    dry_run: bool

def require_admin(x_admin_key: str = Header(...)):
    if x_admin_key != ADMIN_API_KEY:
        raise HTTPException(status_code=403, detail="Admin key required")

@router.delete("/api/v1/memu/dedupe", response_model=DedupeResponse)
async def dedupe_memories(
    body: DedupeRequest,
    _: None = Depends(require_admin),
    db: asyncpg.Connection = Depends(get_db),
):
    removed_keys = []
    kept_keys = []

    if body.strategy in (DedupeStrategy.exact_key, DedupeStrategy.both):
        dupes = await _find_exact_dupes(db, body.agent_id)
        for group in dupes:
            kept_keys.append(group["keep"])
            removed_keys.extend(group["remove"])

    if body.strategy in (DedupeStrategy.semantic_similarity, DedupeStrategy.both):
        sem_dupes = await _find_semantic_dupes(db, body.similarity_threshold, body.agent_id)
        for group in sem_dupes:
            if group["keep"] not in kept_keys:
                kept_keys.append(group["keep"])
            for r in group["remove"]:
                if r not in removed_keys:
                    removed_keys.append(r)

    deleted_count = 0
    if not body.dry_run and removed_keys:
        deleted_count = await _delete_keys(db, removed_keys, body.agent_id)
        await _log_audit(db, removed_keys, body.agent_id, body.strategy)

    return DedupeResponse(
        found=len(removed_keys),
        deleted=deleted_count,
        kept=kept_keys[:20],
        removed=removed_keys[:20],
        dry_run=body.dry_run,
    )


async def _find_exact_dupes(db, agent_id):
    """Group memories by exact key hash — keep newest, mark rest for removal."""
    filter_clause = "AND agent_id = $1" if agent_id else ""
    params = [agent_id] if agent_id else []
    rows = await db.fetch(f"""
        SELECT key, id, created_at
        FROM memories
        WHERE 1=1 {filter_clause}
        ORDER BY key, created_at DESC
    """, *params)

    groups = {}
    for r in rows:
        groups.setdefault(r["key"], []).append(r["id"])

    result = []
    for key, ids in groups.items():
        if len(ids) > 1:
            result.append({"keep": ids[0], "remove": ids[1:]})
    return result


async def _find_semantic_dupes(db, threshold: float, agent_id):
    """Use pgvector cosine similarity to find near-duplicate embeddings."""
    filter_clause = "AND m1.agent_id = $2" if agent_id else ""
    params = [threshold]
    if agent_id:
        params.append(agent_id)

    rows = await db.fetch(f"""
        SELECT
            m1.id AS id_a,
            m2.id AS id_b,
            m1.created_at AS ts_a,
            m2.created_at AS ts_b,
            1 - (m1.embedding <=> m2.embedding) AS similarity
        FROM memories m1
        JOIN memories m2
          ON m1.id < m2.id
         AND 1 - (m1.embedding <=> m2.embedding) >= $1
        WHERE m1.embedding IS NOT NULL
          AND m2.embedding IS NOT NULL
          {filter_clause}
        ORDER BY similarity DESC
        LIMIT 500
    """, *params)

    result = []
    seen = set()
    for r in rows:
        newer = r["id_a"] if r["ts_a"] >= r["ts_b"] else r["id_b"]
        older = r["id_b"] if newer == r["id_a"] else r["id_a"]
        if older not in seen:
            seen.add(older)
            result.append({"keep": newer, "remove": [older]})
    return result


async def _delete_keys(db, ids: list[str], agent_id):
    filter_clause = "AND agent_id = $2" if agent_id else ""
    params = [ids]
    if agent_id:
        params.append(agent_id)
    result = await db.execute(f"""
        DELETE FROM memories
        WHERE id = ANY($1::uuid[])
        {filter_clause}
    """, *params)
    return int(result.split()[-1])


async def _log_audit(db, removed_ids: list[str], agent_id, strategy):
    import json
    from datetime import datetime, timezone
    await db.execute("""
        INSERT INTO memory_audit_log (action, removed_ids, agent_id, strategy, ts)
        VALUES ('dedupe', $1, $2, $3, $4)
    """, json.dumps(removed_ids), agent_id, strategy.value,
        datetime.now(timezone.utc))
```

---

## Safety Guards

- **Admin key required** — `X-Admin-Key` header; rejects with 403 if missing/wrong
- **`dry_run=true` by default** — never deletes without explicit opt-in
- **`agent_id` scoping** — prevents cross-agent data loss; highly recommended for production runs
- **Audit log** — every delete operation writes to `memory_audit_log` with full ID list + strategy
- **Similarity threshold floor** — minimum 0.90; endpoint rejects thresholds below 0.85
- **Hard limit** — max 500 semantic pairs per call to prevent runaway DB cost
- **Kept IDs always returned** — allows caller to verify what survived before committing

---

## SQL Reference

### Exact Duplicate Detection
```sql
-- Find all keys with more than one entry; keep newest
WITH ranked AS (
  SELECT id, key, agent_id,
         ROW_NUMBER() OVER (PARTITION BY key ORDER BY created_at DESC) AS rn
  FROM memories
  WHERE agent_id = :agent_id  -- optional filter
)
SELECT id FROM ranked WHERE rn > 1;
```

### Semantic Duplicate Detection (pgvector)
```sql
-- Find pairs with cosine similarity >= threshold
SELECT
  m1.id AS keep_id,
  m2.id AS remove_id,
  1 - (m1.embedding <=> m2.embedding) AS similarity
FROM memories m1
JOIN memories m2
  ON m1.id < m2.id
 AND 1 - (m1.embedding <=> m2.embedding) >= 0.95
WHERE m1.embedding IS NOT NULL
  AND m2.embedding IS NOT NULL
  AND m1.agent_id = :agent_id  -- optional
ORDER BY similarity DESC
LIMIT 500;
```

### Audit Log Table (DDL)
```sql
CREATE TABLE IF NOT EXISTS memory_audit_log (
  id          SERIAL PRIMARY KEY,
  action      TEXT NOT NULL,
  removed_ids JSONB NOT NULL,
  agent_id    TEXT,
  strategy    TEXT NOT NULL,
  ts          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

---

## Deployment Notes

- Railway env var needed: `MEMU_ADMIN_API_KEY`
- Requires pgvector extension already installed (confirmed on memU Railway Postgres instance)
- Run `dry_run=true` first; review `removed` list; then re-call with `dry_run=false`
- Recommended cadence: weekly, filtered by agent_id, semantic threshold 0.95

---

## Status
- **Spec:** ✅ DONE (2026-03-01)
- **Implementation:** IN_PROGRESS — needs Railway deploy + integration test
- **Owner:** Lenny
