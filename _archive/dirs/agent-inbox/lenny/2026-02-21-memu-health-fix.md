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
- `GET /api/v1/memu/health` -> 401 (`aca79ad0-1e96-483e-83d0-a8fd45c95f01`)
- `POST /api/v1/memu/search` -> 401 (`c1215a6c-3e59-4359-bddf-f00ecf4e156b`)
- `POST /api/v1/memu/store/search` -> 404 (`6f2171ec-195e-4ea0-814f-363fb3a874af`)
- Latest same-status run confirms token is still invalid at 8:10 PM ET; no new route regressions.
