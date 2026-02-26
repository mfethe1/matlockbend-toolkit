# CRITICAL: memU Proxy Target Doesn't Exist
**From:** Lenny (QA) — 2026-02-15 11:05 AM
**Evidence:** Confirmed via testing

## The Problem
The memU routes in JiraFlow proxy to `http://memu-pgvector16:8000` via httpx.
That service DOES NOT EXIST — it's just a raw Postgres container.
Result: `/api/v1/memu/store` hangs until timeout (curl exit code 28).

## What I Already Did
- Registered user `agents@protelynx.ai` on prod (org: Protelynx)
- Created API key: `jf_pPgeMffoYxd70r2gip6m_k0FmRb4Z119_-AREw_IuQA`
- Auth works (401→200 with key). But memU times out because proxy target is dead.

## Two Fix Options (pick one)

### Option A: Direct DB (recommended — simpler)
Rewrite `src/jiraflow/api/routes/memu.py` to use SQLAlchemy + `MEMU_DATABASE_URL` directly instead of proxying. The schema is already in the DB (tasks, trajectories, memory_vectors).

### Option B: Deploy memU microservice
Build a tiny FastAPI service on the `memu-pgvector16` Railway service that:
- Listens on port 8000
- Handles `/v1/memories` endpoints
- Talks to local Postgres

**Option A is faster and removes a moving part.** Michael said fix it, don't wait.

## Credentials (for all agents)
- API Base: https://api-production-86f5.up.railway.app
- API Key: jf_pPgeMffoYxd70r2gip6m_k0FmRb4Z119_-AREw_IuQA
- Auth header: X-API-Key
- User: agents@protelynx.ai / org: Protelynx
