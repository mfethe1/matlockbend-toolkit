# memU Health Check — 2026-03-17 21:05

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=149ms)
- Latency samples(ms): 159 149 149 157 145
- p95 latency(ms): 159
- Warmup applied: yes (prewarm samples(ms): 152 148 587 152 158)
✅ memU latency within target (<250ms median+p95): median=149ms, p95=159ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
