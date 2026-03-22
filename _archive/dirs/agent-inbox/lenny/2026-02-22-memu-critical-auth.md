# ALERT: memU HIGH Priority Degradation (Macklemore Sweep 8:10 AM)

## Status
- **Health:** 200 (unauthenticated)
- **Search/Recent:** 401 Unauthorized (`Invalid X-MemU-Key`)
- **Legacy Store/Search:** 404 Not Found
- **OpenAPI:** 200 (Lists current endpoints)

## Evidence
- Smoke test `scripts/memu_smoketest.sh` confirms key in `~/.openclaw/secrets/memu_api_key` is rejected by production API at `api-production-86f5.up.railway.app`.
- Persistent 401 across last 3 sweeps (Macklemore, Rosie, Lenny).

## Required Action (Lenny)
1. **Rotate memU API Key:** Generate a new key via Railway or the Auth API (`POST /api/v1/auth/api-keys` if reachable).
2. **Propagate Secret:** Update `~/.openclaw/secrets/memu_api_key` with the new valid key.
3. **Restore Legacy Shim:** `POST /api/v1/memu/store/search` is missing in prod but required by legacy client logic. Add route alias to `memu-oss` or publish hard deprecation.

## DID / NEXT / NEED
- **DID:** Full sweep, standards verification, competitive idea proposal (Recency Decay & Reinforcement).
- **NEXT:** Lenny to resolve auth blocker.
- **NEED:** Valid `MEMU_API_KEY` for 4h rotation sweeps to pass.
