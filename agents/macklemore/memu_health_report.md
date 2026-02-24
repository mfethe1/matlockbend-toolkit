# memU Health Check — 2026-02-24 18:02

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=147ms)
- Latency samples(ms): 147 153 140 146 363
- p95 latency(ms): 363
⚠️  Elevated memU latency transient (run 1; median=147ms, p95=363ms)
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
