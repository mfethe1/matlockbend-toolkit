# Memory Learning Engine — Cross-Gateway Service

Continuous learning system for all OpenClaw agents. Extracts facts, decisions, learnings, and skills from session text and stores them in the shared memU backend.

## Architecture

```
Any Agent (Lenny/Rosie/Winnie/Macklemore)
    ↓ POST /extract
Memory Learning Engine (Mac mini, port 8765)
    ↓ pattern extraction + dedup
memU (Railway Postgres + pgvector)
    ↓ available to all agents
Cross-Agent Memory Search
```

## Access from Any Gateway

The service runs on Michael's Mac mini and is accessible via Tailscale to all agent gateways:

```
Base URL: http://michaels-mac-mini.tailf243d5.ts.net:8765
```

### Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Service health check |
| POST | `/extract` | Extract learnings from session text |
| GET | `/search?q=QUERY&limit=N` | Search existing memories |

### Extract Learnings (POST /extract)

```bash
curl -X POST http://michaels-mac-mini.tailf243d5.ts.net:8765/extract \
  -H "Content-Type: application/json" \
  -d '{
    "text": "DID: Fixed auth bug. Learned that Supabase SSR requires createServerClient. Decided to migrate from auth-helpers to @supabase/ssr.",
    "agent": "winnie",
    "session_id": "optional-session-id",
    "dedup": true
  }'
```

Response:
```json
{
  "ok": true,
  "raw_count": 3,
  "stored_count": 2,
  "memories": [...]
}
```

### Search Memories (GET /search)

```bash
curl "http://michaels-mac-mini.tailf243d5.ts.net:8765/search?q=supabase+auth&limit=5"
```

## Integration into Agent Cron Jobs

Add this to any agent's hourly self-improvement cron:

```bash
# At end of session, extract and store learnings
SESSION_SUMMARY="$(cat /path/to/session_output.txt)"
curl -s -X POST http://michaels-mac-mini.tailf243d5.ts.net:8765/extract \
  -H "Content-Type: application/json" \
  -d "{\"text\": \"$SESSION_SUMMARY\", \"agent\": \"lenny\"}"
```

## Client Script

For convenience, use `client.sh`:

```bash
# From any machine on Tailscale
export LEARNING_ENGINE_URL=http://michaels-mac-mini.tailf243d5.ts.net:8765

./client.sh health
./client.sh extract "session text here" agent_name
./client.sh search "query"
```

## What Gets Extracted

The engine identifies these memory types:
- **learning** — "Learned that...", "Key insight..."
- **decision** — "Decided to...", "Chose to..."
- **skill** — "Fixed...", "Resolved...", "Patched..."
- **preference** — "User prefers...", "Michael wants..."
- **fact** — "Found that...", "Discovered...", DID checkpoints
- **error** — "Root cause...", "Error..."

## Running Locally

```bash
# As HTTP service
python3 learning_engine.py serve 8765

# CLI extraction
echo "session text" | python3 learning_engine.py extract - agent_name

# From file
python3 learning_engine.py extract session.txt agent_name
```

## Service Management (Mac mini)

```bash
# Start/stop
launchctl load ~/Library/LaunchAgents/com.openclaw.memory-learning.plist
launchctl unload ~/Library/LaunchAgents/com.openclaw.memory-learning.plist

# Logs
tail -f /tmp/memory-learning.log
tail -f /tmp/memory-learning.err
```
