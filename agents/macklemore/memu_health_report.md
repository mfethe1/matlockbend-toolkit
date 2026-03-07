# memU Health Check — 2026-03-07 16:04

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=132ms)
- Latency samples(ms): 131 127 139 132 148
- p95 latency(ms): 148
- Warmup applied: yes (prewarm samples(ms): 156 626 133 132 141)
✅ memU latency within target (<250ms median+p95): median=132ms, p95=148ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
