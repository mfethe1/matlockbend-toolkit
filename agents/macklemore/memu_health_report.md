# memU Health Check — 2026-02-24 20:02

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=196ms)
- Latency samples(ms): 227 196 190 196 559
- p95 latency(ms): 559
⚠️  High memU latency spike (median=196ms, p95=559ms)
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
