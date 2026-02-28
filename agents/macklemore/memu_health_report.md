# memU Health Check — 2026-02-28 09:06

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=183ms)
- Latency samples(ms): 167 273 198 183 177
- p95 latency(ms): 273
ℹ️  Isolated tail-latency spike (median=183ms, p95=273ms, samples>=250ms=1/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
