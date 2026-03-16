# memU Health Check — 2026-03-16 12:07

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=150ms)
- Latency samples(ms): 160 150 149 149 176
- p95 latency(ms): 176
✅ memU latency within target (<250ms median+p95): median=150ms, p95=176ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
