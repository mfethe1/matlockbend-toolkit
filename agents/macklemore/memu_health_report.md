# memU Health Check — 2026-03-01 21:05

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=336ms)
- Latency samples(ms): 336 175 432 338 129
- p95 latency(ms): 432
⚠️  Elevated memU latency transient (run 1; median=336ms, p95=432ms, samples>=250ms=3/5)
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
