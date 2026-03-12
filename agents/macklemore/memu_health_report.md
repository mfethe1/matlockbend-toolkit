# memU Health Check — 2026-03-12 07:06

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=135ms)
- Latency samples(ms): 127 135 127 156 135
- p95 latency(ms): 156
✅ memU latency within target (<250ms median+p95): median=135ms, p95=156ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
