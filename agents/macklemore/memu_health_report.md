# memU Health Check — 2026-03-12 21:07

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=149ms)
- Latency samples(ms): 181 149 139 130 381
- p95 latency(ms): 381
ℹ️  Isolated tail-latency spike (median=149ms, p95=381ms, samples>=250ms=1/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
