# memU Health Check — 2026-03-11 20:48

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=143ms)
- Latency samples(ms): 138 148 132 145 143
- p95 latency(ms): 148
- Warmup applied: yes (prewarm samples(ms): 952 1160 185 136 137)
✅ memU latency within target (<250ms median+p95): median=143ms, p95=148ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
