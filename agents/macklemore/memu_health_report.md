# memU Health Check — 2026-02-27 14:03

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=202ms)
- Latency samples(ms): 255 202 270 195 162
- p95 latency(ms): 270
ℹ️  Isolated tail-latency spike (median=202ms, p95=270ms, samples>=250ms=2/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
