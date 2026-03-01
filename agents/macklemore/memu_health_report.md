# memU Health Check — 2026-03-01 17:04

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=161ms)
- Latency samples(ms): 454 125 193 156 161
- p95 latency(ms): 454
- Warmup applied: yes (prewarm samples(ms): 190 1183 176 171 126)
ℹ️  Isolated tail-latency spike (median=161ms, p95=454ms, samples>=250ms=1/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
