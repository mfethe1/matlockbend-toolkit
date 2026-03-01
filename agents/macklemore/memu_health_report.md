# memU Health Check — 2026-03-01 13:05

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=206ms)
- Latency samples(ms): 166 206 233 157 444
- p95 latency(ms): 444
ℹ️  Isolated tail-latency spike (median=206ms, p95=444ms, samples>=250ms=1/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
