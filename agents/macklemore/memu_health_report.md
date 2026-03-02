# memU Health Check — 2026-03-02 09:27

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=172ms)
- Latency samples(ms): 132 441 188 167 172
- p95 latency(ms): 441
ℹ️  Isolated tail-latency spike (median=172ms, p95=441ms, samples>=250ms=1/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
