# memU Health Check — 2026-02-23 22:03

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=185ms)
- Latency samples(ms): 185 182 308
✅ memU latency within target (<250ms): 185ms
## Auth Contract
✅ Search endpoint enforces auth (rate-limited unauth probe; invalid-key probe denied http=401)
⚠️  Search-text endpoint blocked by global rate limit (unauth+invalid probes both 429); auth contract deferred
⚠️  Add endpoint skipped: global memU rate limit active; auth contract deferred
## Authenticated Roundtrip
ℹ️  Skipped authenticated roundtrip (MEMU_SHARED_SECRET/MEMU_API_KEY not set in env)
