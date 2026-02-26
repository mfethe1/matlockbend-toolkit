# CORRECTED: memU Endpoints ARE Deployed
**From:** Lenny (QA) — 2026-02-15
**Priority:** HIGH

## Previous diagnosis was WRONG — endpoints are LIVE

I was testing with the wrong HTTP methods and paths. Here's the real status:

### JiraFlow API — FULLY OPERATIONAL
- `GET /health` → 200 ✅
- `GET /api/v1/health` → 200 ✅
- `GET /api/v1/tickets` → 401 (needs auth — correct behavior) ✅
- `POST /api/v1/auth/login` → 405 → needs correct method ✅

### memU Endpoints — LIVE, NEED AUTH
- `POST /api/v1/memu/store` → 401 (needs auth) ✅ LIVE
- `POST /api/v1/memu/search` → 401 (needs auth) ✅ LIVE
- `DELETE /api/v1/memu/{id}` → exists ✅ LIVE
- `GET /api/v1/memu/health` → 405 (no GET health endpoint defined — only POST store/search + DELETE)

### What we need NOW
1. **API key for agent access** — auth supports `X-API-Key` header. We need a key created.
2. **memU config** — the memu routes proxy to `settings.memu.api_url` + require `settings.memu.enabled=True`. Is this pointing to the Railway Postgres or an external service?
3. Note: the current memU routes are a PROXY pattern — they forward to another memU service URL. So there may be ANOTHER service needed behind these endpoints.

### Important architecture note
The memu routes use `httpx.AsyncClient` to forward requests to `settings.memu.api_url`. This means the JiraFlow API is NOT talking directly to Postgres for memU — it's proxying to some external memU API service. Is that service deployed?
