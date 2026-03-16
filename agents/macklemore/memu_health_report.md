# memU Health Check — 2026-03-16 13:05

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=152ms)
- Latency samples(ms): 152 134 156 134 424
- p95 latency(ms): 424
- Warmup applied: yes (prewarm samples(ms): 153 155 505 143 150)
ℹ️  Isolated tail-latency spike (median=152ms, p95=424ms, samples>=250ms=1/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
