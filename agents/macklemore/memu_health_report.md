# memU Health Check — 2026-02-26 08:10

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=146ms)
- Latency samples(ms): 140 141 156 146 153
- p95 latency(ms): 156
✅ memU latency within target (<250ms median+p95): median=146ms, p95=156ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
