# memU Health Check — 2026-02-25 18:47

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=157ms)
- Latency samples(ms): 146 154 157 167 161
- p95 latency(ms): 167
- Warmup applied: yes (prewarm samples(ms): 146 170 163 163 1158)
✅ memU latency within target (<250ms median+p95): median=157ms, p95=167ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
