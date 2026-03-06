# memU Health Check — 2026-03-06 14:04

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=140ms)
- Latency samples(ms): 293 126 124 193 140
- p95 latency(ms): 293
ℹ️  Isolated tail-latency spike (median=140ms, p95=293ms, samples>=250ms=1/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
