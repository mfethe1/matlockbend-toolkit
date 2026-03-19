# memU Health Check — 2026-03-18 22:05

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=150ms)
- Latency samples(ms): 1149 150 133 130 285
- p95 latency(ms): 1149
- Warmup applied: yes (prewarm samples(ms): 149 2148 153 144 148)
⚠️  High memU latency spike (median=150ms, p95=1149ms)
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
