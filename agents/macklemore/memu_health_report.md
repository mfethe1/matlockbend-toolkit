# memU Health Check — 2026-05-01 11:12

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
- Local fumemory: http://127.0.0.1:8000
✅ Health endpoint OK (http=200, latency=130ms)
- Latency samples(ms): 144 130 95 220 110
- p95 latency(ms): 220
✅ memU latency within target (<250ms median+p95): median=130ms, p95=220ms
## Local fumemory
✅ Local fumemory healthy (http=200)
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
ℹ️  Skipped authenticated roundtrip (MEMU_SHARED_SECRET/MEMU_API_KEY not set in env)
