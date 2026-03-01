# memU Health Check — 2026-02-28 22:05

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=178ms)
- Latency samples(ms): 182 471 140 163 178
- p95 latency(ms): 471
ℹ️  Isolated tail-latency spike (median=178ms, p95=471ms, samples>=250ms=1/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
