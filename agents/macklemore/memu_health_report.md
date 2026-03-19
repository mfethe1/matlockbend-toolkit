# memU Health Check — 2026-03-19 13:07

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
- Local fumemory: http://127.0.0.1:8000
✅ Health endpoint OK (http=200, latency=146ms)
- Latency samples(ms): 138 155 146 132 147
- p95 latency(ms): 155
✅ memU latency within target (<250ms median+p95): median=146ms, p95=155ms
## Local fumemory
✅ Local fumemory recovered via auto-start (http=200)
- PID: 14916
- Log: /tmp/fumemory_local_uvicorn.log
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
ℹ️  Skipped authenticated roundtrip (MEMU_SHARED_SECRET/MEMU_API_KEY not set in env)
