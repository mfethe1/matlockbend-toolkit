# memU Health Check — 2026-02-24 15:04

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=150ms)
- Latency samples(ms): 160 150 146 148 743
- p95 latency(ms): 743
⚠️  High memU latency (median=150ms, p95=743ms)
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
