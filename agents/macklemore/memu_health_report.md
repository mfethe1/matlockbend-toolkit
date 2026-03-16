# memU Health Check — 2026-03-15 21:04

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=174ms)
- Latency samples(ms): 155 174 1195 156 198
- p95 latency(ms): 1195
- Warmup applied: yes (prewarm samples(ms): 165 554 188 260 160)
⚠️  High memU latency spike (median=174ms, p95=1195ms)
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
