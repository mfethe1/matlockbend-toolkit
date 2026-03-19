# memU Health Check — 2026-03-19 09:47

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
- Local fumemory: http://127.0.0.1:8000
✅ Health endpoint OK (http=200, latency=130ms)
- Latency samples(ms): 130 145 124 134 128
- p95 latency(ms): 145
✅ memU latency within target (<250ms median+p95): median=130ms, p95=145ms
## Local fumemory
✅ Local fumemory recovered via auto-start (http=200)
- PID: 1542
- Log: /tmp/fumemory_local_uvicorn.log
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
ℹ️  Skipped authenticated roundtrip (MEMU_SHARED_SECRET/MEMU_API_KEY not set in env)
