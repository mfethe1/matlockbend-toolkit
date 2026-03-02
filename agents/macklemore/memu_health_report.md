# memU Health Check — 2026-03-02 08:05

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=199ms)
- Latency samples(ms): 148 199 249 220 164
- p95 latency(ms): 249
✅ memU latency within target (<250ms median+p95): median=199ms, p95=249ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
