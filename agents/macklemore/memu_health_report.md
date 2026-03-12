# memU Health Check — 2026-03-12 17:07

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=142ms)
- Latency samples(ms): 308 156 142 137 132
- p95 latency(ms): 308
ℹ️  Isolated tail-latency spike (median=142ms, p95=308ms, samples>=250ms=1/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
