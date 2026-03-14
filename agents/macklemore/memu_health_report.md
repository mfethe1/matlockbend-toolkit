# memU Health Check — 2026-03-14 06:05

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=123ms)
- Latency samples(ms): 121 119 126 123 123
- p95 latency(ms): 126
✅ memU latency within target (<250ms median+p95): median=123ms, p95=126ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
