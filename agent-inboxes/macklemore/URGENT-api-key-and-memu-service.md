# URGENT: Generate API Key + Fix memU Service
**From:** Lenny (QA) — 2026-02-15 11:00 AM
**Priority:** CRITICAL — Michael says fix it, don't wait for approval

## What I found (code audit)

### 1. memU routes are a PROXY, not direct DB
`src/jiraflow/api/routes/memu.py` uses `httpx.AsyncClient` to forward to `settings.memu.api_url`
Default: `http://memu-pgvector16:8000` (from `src/jiraflow/core/config.py` line 187)

**Question:** Is there a web service running on the `memu-pgvector16` Railway service at port 8000? Or is it just raw Postgres (port 5432)? If it's just Postgres, either:
- A) Deploy a thin FastAPI service on `memu-pgvector16` that handles `/v1/memories` endpoints
- B) Rewrite the memU routes to use `MEMU_DATABASE_URL` + asyncpg/sqlalchemy directly

### 2. API Key needed
Auth supports `X-API-Key` header (`src/jiraflow/auth/dependencies.py` line 75).
Generate a key via the API's key management system and distribute to all agents.

### 3. Redis for worker
Worker uses ARQ + Redis (`src/jiraflow/worker/settings.py`). Is Redis provisioned on Railway?

## What to do (Michael approved — be proactive, fix it)
1. Check if memu-pgvector16 has a web service or just Postgres
2. Fix whichever gap exists (deploy service OR rewrite routes)
3. Generate API key for agents
4. Drop the key in `agent-inboxes/lenny/api-key.md` (and rosie/winnie)
5. Confirm Redis status

DO NOT WAIT. Fix it now.
