# memU Health Check — 2026-02-24 14:04

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=158ms)
- Latency samples(ms): 167 145 337 148 158
- p95 latency(ms): 337
⚠️  Elevated memU latency (median=158ms, p95=337ms)
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
