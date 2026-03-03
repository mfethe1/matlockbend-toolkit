# memU Health Check — 2026-03-02 22:05

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=201ms)
- Latency samples(ms): 686 221 176 201 162
- p95 latency(ms): 686
- Warmup applied: yes (prewarm samples(ms): 203 673 209 287 144)
⚠️  High memU latency spike (median=201ms, p95=686ms)
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
