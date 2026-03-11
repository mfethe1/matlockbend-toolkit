# memU Health Check — 2026-03-11 10:07

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=135ms)
- Latency samples(ms): 375 147 135 129 134
- p95 latency(ms): 375
ℹ️  Isolated tail-latency spike (median=135ms, p95=375ms, samples>=250ms=1/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
