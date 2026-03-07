# memU Health Check — 2026-03-07 15:04

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=141ms)
- Latency samples(ms): 154 141 128 132 640
- p95 latency(ms): 640
- Warmup applied: yes (prewarm samples(ms): 625 599 143 130 645)
⚠️  High memU latency spike (median=141ms, p95=640ms)
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
