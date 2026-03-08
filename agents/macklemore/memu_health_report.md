# memU Health Check — 2026-03-07 19:04

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=142ms)
- Latency samples(ms): 132 142 148 130 145
- p95 latency(ms): 148
- Warmup applied: yes (prewarm samples(ms): 139 602 139 129 134)
✅ memU latency within target (<250ms median+p95): median=142ms, p95=148ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
