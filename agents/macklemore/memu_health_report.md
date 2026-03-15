# memU Health Check — 2026-03-15 14:05

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=150ms)
- Latency samples(ms): 139 151 126 169 150
- p95 latency(ms): 169
✅ memU latency within target (<250ms median+p95): median=150ms, p95=169ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
