# memU Health Check — 2026-03-06 19:04

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=130ms)
- Latency samples(ms): 123 139 153 130 129
- p95 latency(ms): 153
✅ memU latency within target (<250ms median+p95): median=130ms, p95=153ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
