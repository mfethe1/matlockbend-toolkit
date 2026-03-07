# memU Health Check — 2026-03-07 14:04

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=143ms)
- Latency samples(ms): 143 145 148 134 135
- p95 latency(ms): 148
- Warmup applied: yes (prewarm samples(ms): 131 128 129 621 133)
✅ memU latency within target (<250ms median+p95): median=143ms, p95=148ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
