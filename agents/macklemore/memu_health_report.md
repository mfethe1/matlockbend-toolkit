# memU Health Check — 2026-02-24 19:02

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=225ms)
- Latency samples(ms): 241 225 352 178 192
- p95 latency(ms): 352
ℹ️  Isolated tail-latency spike (median=225ms, p95=352ms, samples>=250ms=1/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
