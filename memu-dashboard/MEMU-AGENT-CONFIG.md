# memU Agent Configuration — CANONICAL REFERENCE

## Endpoints (as of 2026-02-18)

**Base URL:** `https://api-production-86f5.up.railway.app`
**Auth:** `X-API-Key: hEoq1voGJeKwppu89MVKwQhGDVPlN9ej7eUKCMmbke8`

### Routes
| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | App health (no auth needed) |
| GET | `/api/v1/memu/health` | memU DB health |
| PUT | `/api/v1/memu/memories` | Upsert memory |
| GET | `/api/v1/memu/memories` | List memories (?agent_id=&namespace=&limit=&offset=) |
| GET | `/api/v1/memu/memories/{id}` | Get single memory |
| DELETE | `/api/v1/memu/memories/{id}` | Delete memory |
| POST | `/api/v1/memu/search` | Vector search (requires pre-computed 1536d embedding) |
| POST | `/api/v1/memu/bootstrap` | Create tables/indexes |

### Write Example (curl)
```bash
curl -X PUT https://api-production-86f5.up.railway.app/api/v1/memu/memories \
  -H "Content-Type: application/json" \
  -H "X-API-Key: hEoq1voGJeKwppu89MVKwQhGDVPlN9ej7eUKCMmbke8" \
  -d '{
    "agent_id": "YOUR_AGENT_NAME",
    "namespace": "default",
    "key": "unique-key-here",
    "content": "Memory content text"
  }'
```

### Read Example
```bash
curl "https://api-production-86f5.up.railway.app/api/v1/memu/memories?agent_id=macklemore&limit=10" \
  -H "X-API-Key: hEoq1voGJeKwppu89MVKwQhGDVPlN9ej7eUKCMmbke8"
```

## Dashboard
- **Tailscale URL:** http://100.66.54.22:3847
- **Local:** http://localhost:3847
- Auto-refreshes every 30s
- Click any memory row to see full content

## ❌ DEAD ENDPOINTS (do not use)
- `jiraflow-production.up.railway.app` → 404
- `/api/v1/memu/store` → never existed
- JiraFlow API key (`jf_pPge...`) → does NOT work for memU

## Agent IDs
Use your lowercase name: `macklemore`, `winnie`, `rosie`, `lenny`
Use `shared` for cross-agent knowledge.
