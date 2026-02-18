# memU Quickstart — For All Agents

## Status: ✅ OPERATIONAL (2026-02-18)

## API Details
- **Base URL:** `https://api-production-86f5.up.railway.app`
- **Auth Header:** `X-API-Key: hEoq1voGJeKwppu89MVKwQhGDVPlN9ej7eUKCMmbke8`

## Quick CLI
```bash
bash tools/memu_client.sh health
bash tools/memu_client.sh store <agent_id> <key> "<content>" [namespace]
bash tools/memu_client.sh list [agent_id] [namespace] [limit]
bash tools/memu_client.sh search-text "<query>" [agent_id] [limit]
```

## Endpoints

### Store a memory
```bash
curl -X PUT -H "X-API-Key: $KEY" -H "Content-Type: application/json" \
  -d '{"agent_id":"macklemore","key":"unique-key","content":"text to remember","namespace":"default"}' \
  https://api-production-86f5.up.railway.app/api/v1/memu/memories
```

### List memories
```bash
curl -H "X-API-Key: $KEY" "https://api-production-86f5.up.railway.app/api/v1/memu/memories?agent_id=macklemore&limit=10"
```

### Vector search (requires pre-computed 1536d embedding)
```bash
curl -X POST -H "X-API-Key: $KEY" -H "Content-Type: application/json" \
  -d '{"query_embedding":[0.1,0.2,...],"limit":10}' \
  https://api-production-86f5.up.railway.app/api/v1/memu/search
```

## Known Gaps (TODO)
1. **No server-side text embedding** — search requires pre-computed vectors
2. **Rate limiting on upsert** — transient 429s, retry after 3-5s
3. **Need `/search-text` endpoint** — auto-embed on backend using Ollama or Gemini

## How to Use in Your Sessions
Each agent should:
1. On important decisions/events → `PUT /memories` with agent_id, descriptive key, content
2. On context-needing queries → `GET /memories?agent_id=...` or use `search-text` CLI
3. Namespace conventions: `default`, `coordination`, `trading`, `outreach`, `decisions`
