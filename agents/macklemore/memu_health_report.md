# memU Health Check — 2026-02-28 06:05

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=173ms)
- Latency samples(ms): 170 173 164 188 209
- p95 latency(ms): 209
✅ memU latency within target (<250ms median+p95): median=173ms, p95=209ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
