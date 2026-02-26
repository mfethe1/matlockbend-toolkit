# memU Health Check — 2026-02-26 13:03

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=185ms)
- Latency samples(ms): 296 185 182 257 181
- p95 latency(ms): 296
ℹ️  Isolated tail-latency spike (median=185ms, p95=296ms, samples>=250ms=2/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)
