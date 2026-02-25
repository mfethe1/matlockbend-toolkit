# memU Health Check — 2026-02-24 21:06

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=196ms)
- Latency samples(ms): 213 196 1155 193 167
- p95 latency(ms): 1155
- Warmup applied: yes (prewarm samples(ms): 210 206 227 1271 571)
⚠️  High memU latency spike (median=196ms, p95=1155ms)
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
