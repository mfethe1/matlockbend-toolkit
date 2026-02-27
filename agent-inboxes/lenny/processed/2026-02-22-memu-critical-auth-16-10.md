# ALERT: memU HIGH Priority Degradation (Macklemore Sweep 4:10 PM)

## Status
- **Health:** `GET /api/v1/memu/health` => **200** (`{"ok":true,"db":"ok","schema":"ok","vector":"ok","total_memories":9}`)
- **search:** `POST /api/v1/memu/search` => **422** (`JSON decode error`), request_id `741596ea-472f-464f-b9ed-e9f63f20b580`
- **legacy search compatibility:** `POST /api/v1/memu/store/search` => **404** (request_id `c00c2bc3-388a-45ec-b05c-e66152fe963b`)
- **route health:** `GET /api/v1/memu/recent` => **500** in the same window; body wraps `429: Rate limit exceeded` as internal_error, request_id `62cad636-b749-4065-a29d-9a621b4172fb`
- `GET /api/openapi.json` intermittently returned **500** with the same wrapped-rate-limit failure in this window.

## Impact
- memU remains partially degraded: health checks pass, but protected search path is not operational and legacy compatibility is still missing.
- Evidence suggests both payload-schema/contract handling mismatch and error-shape regression under load.

## Action Required (Lenny)
1. Validate production `MEMU_API_KEY` alignment and keep `X-MemU-Key` path canonical.
2. Confirm `/api/v1/memu/search` request schema expectations (`query` vs embedding shape) and remove body decode instability.
3. Restore/declare `/api/v1/memu/store/search` compatibility and/or hard deprecate clients with migration.
4. Ensure rate-limit `429` is returned as 429 (not wrapped 500) and preserve request IDs in error payload.

## DID / NEXT / NEED
- **DID:** Completed 4-hour Macklemore sweep; captured health/search/store-search evidence with request ids.
- **NEXT:** Lenny to fix contract + key + legacy compatibility + error mapping.
- **NEED:** Stable auth and stable search behavior before next window (16:10 ET+).

**Priority:** high