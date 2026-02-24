# memU Health Check — 2026-02-24 18:03

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=148ms)
- Latency samples(ms): 145 160 148 140 150
- p95 latency(ms): 160
✅ memU latency within target (<250ms median+p95): median=148ms, p95=160ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
