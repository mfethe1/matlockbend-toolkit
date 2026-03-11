# memU Health Check — 2026-03-11 15:06

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=136ms)
- Latency samples(ms): 271 342 132 128 136
- p95 latency(ms): 342
ℹ️  Isolated tail-latency spike (median=136ms, p95=342ms, samples>=250ms=2/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
