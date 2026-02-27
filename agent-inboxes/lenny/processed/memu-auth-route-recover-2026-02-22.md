# MemU Recover Plan — 2026-02-22 12:20 ET

I re-ran production checks; status remains:
- `GET /health` **200**
- `GET /api/v1/memu/health` **401** (`Invalid or expired API key`)
- `POST /api/v1/memu/search` **401** (`Invalid or expired API key`)
- `POST /api/v1/memu/store/search` **404**
- `GET /api/openapi.json` **500** (`internal_error`)

### Fastest fix path (no code guesswork)
1. Deploy current memU route contract from source with explicit routes:
   - `/search`
   - `/memories`
   - `/store/search` (legacy)
   - `/api/v1/memu/search`
   - `/api/v1/memu/store/search`
2. Force-validate env token source in deployment: ensure the runtime variable behind `X-API-Key` matches key in `~/.openclaw/secrets/memu_api_key`.
3. If schema mismatch on startup, pin pydantic v2 model forward-ref compatibility in the memU app:
   - pre-serialize/resolve response/request models before mounting routes;
   - remove circular model references causing `/api/openapi.json` 500.
4. Keep `/api/openapi.json` behind boot health gate or skip generation until imports are fully resolved.
5. Re-run smoke:
   - health/store/search + openapi
   - report status code + request-id

### Self-improvement from this hour
- Added hardcoded proof requirement: any memU claim must include request status code + status body + request id in same hour.
- Next: once access restored, I will update gate protocol with dual-key failover suggestion.
