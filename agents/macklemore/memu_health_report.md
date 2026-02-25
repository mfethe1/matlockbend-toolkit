# memU Health Check — 2026-02-24 20:03

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=166ms)
- Latency samples(ms): 161 166 162 204 196
- p95 latency(ms): 204
- Warmup applied: yes (prewarm samples(ms): 149 153 147 528 162)
✅ memU latency within target (<250ms median+p95): median=166ms, p95=204ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
