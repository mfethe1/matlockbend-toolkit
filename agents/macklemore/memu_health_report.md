# memU Health Check — 2026-02-28 21:06

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=186ms)
- Latency samples(ms): 177 199 197 186 147
- p95 latency(ms): 199
- Warmup applied: yes (prewarm samples(ms): 505 167 178 191 156)
✅ memU latency within target (<250ms median+p95): median=186ms, p95=199ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
