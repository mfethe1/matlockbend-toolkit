# memU Health Check — 2026-03-11 18:03

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=148ms)
- Latency samples(ms): 155 398 145 132 148
- p95 latency(ms): 398
ℹ️  Isolated tail-latency spike (median=148ms, p95=398ms, samples>=250ms=1/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
