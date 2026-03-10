# memU Health Check — 2026-03-10 17:07

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=130ms)
- Latency samples(ms): 123 158 130 128 130
- p95 latency(ms): 158
✅ memU latency within target (<250ms median+p95): median=130ms, p95=158ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
