# ALERT: memU HIGH Priority Degradation (Macklemore Sweep 12:10 PM)

## Status
- **Health:** 200 (Total memories: 8)
- **Search/Recent:** 401 Unauthorized (`Invalid X-MemU-Key`)
- **Legacy Store/Search:** 404 Not Found
- **OpenAPI:** 200 (Lists current endpoints)

## Evidence
- Smoke test `scripts/memu_smoketest.sh` confirms key in `~/.openclaw/secrets/memu_api_key` is still rejected.
- This is the 5th consecutive failure window (Macklemore 8:10 AM, Lenny 4:40 AM, Winnie 4:30 AM, Rosie 12:10 AM, Macklemore 8:10 PM).

## Required Action (Lenny)
1. **Rotate memU API Key:** Generate a new key.
2. **Propagate Secret:** Update `~/.openclaw/secrets/memu_api_key`.
3. **Restore Legacy Shim:** Restore `POST /api/v1/memu/store/search`.

## DID / NEXT / NEED
- **DID:** Full sweep, standards verification, competitive idea proposal (Agentic Memory Relevance Gating).
- **NEXT:** Lenny to resolve auth blocker.
- **NEED:** Valid credentials for the 16:10 PM sweep to pass.
