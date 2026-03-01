# memU Health Check — 2026-03-01 05:08

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=167ms)
- Latency samples(ms): 143 175 167 307 162
- p95 latency(ms): 307
ℹ️  Isolated tail-latency spike (median=167ms, p95=307ms, samples>=250ms=1/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
