# memU Health Check — 2026-02-24 17:02

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=153ms)
- Latency samples(ms): 359 152 150 153 156
- p95 latency(ms): 359
⚠️  Elevated memU latency transient (run 1; median=153ms, p95=359ms)
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
