# memU Health Check — 2026-03-01 09:42

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=190ms)
- Latency samples(ms): 195 155 389 147 190
- p95 latency(ms): 389
ℹ️  Isolated tail-latency spike (median=190ms, p95=389ms, samples>=250ms=1/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
