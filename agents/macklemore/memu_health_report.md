# memU Health Check — 2026-03-01 17:05

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=163ms)
- Latency samples(ms): 142 163 157 359 176
- p95 latency(ms): 359
ℹ️  Isolated tail-latency spike (median=163ms, p95=359ms, samples>=250ms=1/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
