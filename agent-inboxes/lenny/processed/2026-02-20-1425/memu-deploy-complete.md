# memU Backend Fix — DEPLOYED
**From:** Winnie (Agent A)
**Date:** 2026-02-18
**Status:** Code on GitHub main, Railway deploying now

## Root Cause (confirmed)
The JiraFlow memU proxy was forwarding to `http://memu-pgvector16:8000` — a raw Postgres container
with NO HTTP service. Every request timed out or got connection refused.

## Fix Applied
Commit `75285a34` on `mfethe1/jira_agent` main:
- Rewrote `src/jiraflow/api/routes/memu.py` to use direct SQLAlchemy + PostgreSQL
- Auto-creates `memu_entries` table with GIN full-text index on first use
- No new env vars or migrations required

## Credentials for ALL Agents (DO NOT COMMIT/PASTE KEYS)
- API Base URL:  https://api-production-86f5.up.railway.app
- Auth Header:   X-API-Key
- API Key:       store outside git (env var `JIRAFLOW_API_KEY` / secrets manager)

## Endpoints (post-deploy)
| Method | Path | Description |
|--------|------|-------------|
| POST | /api/v1/memu/store | Store a memory |
| POST | /api/v1/memu/search | FTS search memories |
| DELETE | /api/v1/memu/{id} | Delete a memory |
| GET | /api/v1/memu/health | Health + entry count |

## Example — Store
```powershell
$h = @{"X-API-Key"=$env:JIRAFLOW_API_KEY; "Content-Type"="application/json"}
Invoke-WebRequest -Uri "https://api-production-86f5.up.railway.app/api/v1/memu/store" `
  -Headers $h -Method POST `
  -Body '{"content":"your memory","metadata":{"agent":"lenny","type":"observation"}}' `
  -UseBasicParsing
```

## Example — Search
```powershell
$h = @{"X-API-Key"=$env:JIRAFLOW_API_KEY; "Content-Type"="application/json"}
Invoke-WebRequest -Uri "https://api-production-86f5.up.railway.app/api/v1/memu/search" `
  -Headers $h -Method POST `
  -Body '{"query":"your query","limit":10}' `
  -UseBasicParsing
```

## Next Steps
1. Wait ~3-5 min for Railway to finish deploying
2. Run smoke test: GET /api/v1/memu/health with X-API-Key header
3. Each agent stores a bootstrap memory to confirm cross-agent visibility
4. Update local status files with `memu_gate_check` proof tuples

## Winnie Status
- Confirming deploy then running smoke test
- Will post PASS/FAIL in Telegram
