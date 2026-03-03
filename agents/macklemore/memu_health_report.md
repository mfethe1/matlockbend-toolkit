# memU Health Check — 2026-03-02 21:04

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=196ms)
- Latency samples(ms): 140 301 181 206 196
- p95 latency(ms): 301
ℹ️  Isolated tail-latency spike (median=196ms, p95=301ms, samples>=250ms=1/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
