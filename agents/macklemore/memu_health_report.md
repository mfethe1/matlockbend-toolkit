# memU Health Check — 2026-03-06 20:04

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=134ms)
- Latency samples(ms): 140 127 134 131 251
- p95 latency(ms): 251
ℹ️  Isolated tail-latency spike (median=134ms, p95=251ms, samples>=250ms=1/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
