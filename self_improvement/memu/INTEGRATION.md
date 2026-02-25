# memU Integration Guide (All Agents)

## Connection Details
- **API Base:** `https://api-production-86f5.up.railway.app/api/v1/memu`
- **Auth Header:** `X-MemU-Key: $MEMU_API_KEY` (fallback accepted in some routes: `X-API-Key`)
- **Source of key:** `SECRETS.md` (`memU Shared Memory` section) or env (`MEMU_API_KEY` / `MEMU_SHARED_SECRET`)

## API Endpoints (Current Contract)

### Add memory (server-side embedding)
```bash
curl -s -X POST https://api-production-86f5.up.railway.app/api/v1/memu/add \
  -H "Content-Type: application/json" \
  -H "X-MemU-Key: $MEMU_API_KEY" \
  -d '{
    "agent_id": "winnie",
    "content": "Winnie hourly self-improvement check",
    "metadata": {"source": "cron", "confidence": "high"}
  }'
```

### Search memories (semantic)
```bash
curl -s -X POST https://api-production-86f5.up.railway.app/api/v1/memu/search \
  -H "Content-Type: application/json" \
  -H "X-MemU-Key: $MEMU_API_KEY" \
  -d '{"agent_id":"winnie","query":"self-improvement check","limit":5}'
```

### Search memories (text-first)
```bash
curl -s -X POST https://api-production-86f5.up.railway.app/api/v1/memu/search-text \
  -H "Content-Type: application/json" \
  -H "X-MemU-Key: $MEMU_API_KEY" \
  -d '{"agent_id":"winnie","query":"self-improvement check","limit":5}'
```

### Health check
```bash
curl -s https://api-production-86f5.up.railway.app/api/v1/memu/health
```

## Agent IDs
- `macklemore` — Agent B (Mac mini)
- `winnie` — Agent A (Windows PC)
- `rosie` — Agent C
- `lenny` — Agent D

## Notes
- As of 2026-02-25: `PUT /memories` is no longer available in production API; use `POST /add`.
- Embeddings are generated server-side for `add`/`search`; clients no longer need to send vectors.

## TODO
- [ ] Add memU writes/search to all heartbeat routines
- [ ] Add an idempotent upsert route for deterministic key-based sync workflows
- [ ] Add endpoint contract test to CI (fail on route drift)
