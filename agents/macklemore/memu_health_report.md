# memU Health Check — 2026-03-06 22:04

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=147ms)
- Latency samples(ms): 260 147 135 150 139
- p95 latency(ms): 260
- Warmup applied: yes (prewarm samples(ms): 135 140 815 565 156)
ℹ️  Isolated tail-latency spike (median=147ms, p95=260ms, samples>=250ms=1/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
