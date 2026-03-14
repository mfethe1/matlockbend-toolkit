# memU Health Check — 2026-03-14 04:05

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=125ms)
- Latency samples(ms): 121 120 137 149 125
- p95 latency(ms): 149
✅ memU latency within target (<250ms median+p95): median=125ms, p95=149ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
