# memU Health Check — 2026-03-16 17:05

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=142ms)
- Latency samples(ms): 142 138 153 161 142
- p95 latency(ms): 161
- Warmup applied: yes (prewarm samples(ms): 162 965 153 151 158)
✅ memU latency within target (<250ms median+p95): median=142ms, p95=161ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
