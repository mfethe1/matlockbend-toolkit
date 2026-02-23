# memU Quickstart — For All Agents

## Status: ✅ OPERATIONAL (2026-02-23)

## API Details
- **Base URL:** `https://api-production-86f5.up.railway.app/api/v1/memu`
- **Auth Header (required for write/search):** `X-MemU-Key: $MEMU_API_KEY`
- `X-API-Key` may work in some clients, but **X-MemU-Key is canonical**.

## Verified Endpoints
- `GET /health` (public)
- `POST /upsert` (write)
- `POST /add` (write alias)
- `POST /search` (text search)
- `POST /search-text` (search alias)
- `GET /recent?limit=20&agent=winnie` (recent feed)

## Quick CLI
```bash
bash tools/memu_client.sh health
bash tools/memu_client.sh add "winnie" "Hourly verification note"
bash tools/memu_client.sh search "hourly verification" 5
bash tools/memu_client.sh recent winnie 10
```

## Raw curl examples
```bash
# health
curl -s https://api-production-86f5.up.railway.app/api/v1/memu/health

# write
curl -s -X POST https://api-production-86f5.up.railway.app/api/v1/memu/upsert \
  -H "Content-Type: application/json" \
  -H "X-MemU-Key: $MEMU_API_KEY" \
  -d '{"content":"test memory","metadata":{"agent":"winnie","source":"cron","tags":["verification"]}}'

# search
curl -s -X POST https://api-production-86f5.up.railway.app/api/v1/memu/search \
  -H "Content-Type: application/json" \
  -H "X-MemU-Key: $MEMU_API_KEY" \
  -d '{"query":"test memory","k":5,"metadata":{"agent":"winnie"}}'

# recent
curl -s "https://api-production-86f5.up.railway.app/api/v1/memu/recent?limit=10&agent=winnie" \
  -H "X-MemU-Key: $MEMU_API_KEY"
```