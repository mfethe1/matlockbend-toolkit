# memU Health Check — 2026-02-27 13:03

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=235ms)
- Latency samples(ms): 235 151 264 260 176
- p95 latency(ms): 264
ℹ️  Isolated tail-latency spike (median=235ms, p95=264ms, samples>=250ms=2/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
