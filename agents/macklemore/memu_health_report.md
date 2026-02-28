# memU Health Check — 2026-02-28 18:04

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=155ms)
- Latency samples(ms): 155 155 362 143 239
- p95 latency(ms): 362
ℹ️  Isolated tail-latency spike (median=155ms, p95=362ms, samples>=250ms=1/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
