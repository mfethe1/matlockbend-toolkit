# memU Health Check — 2026-02-25 11:45

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=157ms)
- Latency samples(ms): 147 157 277 219 153
- p95 latency(ms): 277
ℹ️  Isolated tail-latency spike (median=157ms, p95=277ms, samples>=250ms=1/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
