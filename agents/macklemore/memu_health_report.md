# memU Health Check — 2026-02-28 21:05

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=166ms)
- Latency samples(ms): 150 199 152 166 167
- p95 latency(ms): 199
✅ memU latency within target (<250ms median+p95): median=166ms, p95=199ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
