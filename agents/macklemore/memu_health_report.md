# memU Health Check — 2026-03-06 15:04

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=127ms)
- Latency samples(ms): 122 127 130 123 145
- p95 latency(ms): 145
✅ memU latency within target (<250ms median+p95): median=127ms, p95=145ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
