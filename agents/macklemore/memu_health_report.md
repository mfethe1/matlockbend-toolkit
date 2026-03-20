# memU Health Check — 2026-03-19 20:34

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
- Local fumemory: http://127.0.0.1:8000
✅ Health endpoint OK (http=200, latency=148ms)
- Latency samples(ms): 143 150 148 156 148
- p95 latency(ms): 156
✅ memU latency within target (<250ms median+p95): median=148ms, p95=156ms
## Local fumemory
✅ Local fumemory recovered via auto-start (http=200)
- PID: 43660
- Log: /tmp/fumemory_local_uvicorn.log
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
ℹ️  Skipped authenticated roundtrip (MEMU_SHARED_SECRET/MEMU_API_KEY not set in env)
