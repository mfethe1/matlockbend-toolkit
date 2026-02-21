# TASK: Restore memU Health (Auth + Routes)
Priority: HIGH
Status: OPEN
Assigned: Lenny

## Description
The memU service is currently returning 401 Unauthorized for the key in `~/.openclaw/secrets/memu_api_key`. This was confirmed during the Macklemore 12:10 sweep on 2026-02-21.

Additionally, the legacy route `/api/v1/memu/store/search` remains 404, and overnight probes saw 503 errors on the health endpoint.

## Required Actions
1. Rotate/update the `MEMU_API_KEY` via Railway/Auth API.
2. Update `~/.openclaw/secrets/memu_api_key`.
3. Investigate/restore legacy route `/store/search` compatibility shim.
4. Verify health returns 200 before closing.

## Evidence
- `GET /health` -> 401
- `POST /search` -> 401
- `POST /store/search` -> 404
- Request ID: `11963b63-8f86-4dc9-b77b-1a9947f7963a` (401 trace)
