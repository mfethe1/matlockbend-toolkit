# memU Health Check — 2026-03-11 12:06

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=143ms)
- Latency samples(ms): 461 131 140 143 153
- p95 latency(ms): 461
ℹ️  Isolated tail-latency spike (median=143ms, p95=461ms, samples>=250ms=1/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
