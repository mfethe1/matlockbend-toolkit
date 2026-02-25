# memU Health Check — 2026-02-25 01:47

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=212ms)
- Latency samples(ms): 198 212 288 217 204
- p95 latency(ms): 288
ℹ️  Isolated tail-latency spike (median=212ms, p95=288ms, samples>=250ms=1/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
