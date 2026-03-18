# memU Health Check — 2026-03-18 19:06

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=131ms)
- Latency samples(ms): 131 298 135 131 131
- p95 latency(ms): 298
- Warmup applied: yes (prewarm samples(ms): 149 130 511 141 140)
ℹ️  Isolated tail-latency spike (median=131ms, p95=298ms, samples>=250ms=1/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
