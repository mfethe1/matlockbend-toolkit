# memU

A shared long-term memory system for OpenClaw agents, backed by PostgreSQL/pgvector on Railway.
Use this skill to store persistent knowledge, search past decisions, or retrieve shared context across agents.

## Usage

### 1. Check Health
Verify memU is reachable and authenticated.
```bash
bash tools/memu_client.sh health
```

### 2. Search Memories
Search for relevant context using semantic search.
```bash
# Syntax: bash tools/memu_client.sh search <query> [agent_id] [limit]
bash tools/memu_client.sh search "deployment checklist"
bash tools/memu_client.sh search "feature request" winnie 5
```

### 3. Store Memory
Save a new memory or update an existing one.
```bash
# Syntax: bash tools/memu_client.sh add <agent_id> <key> <content> [namespace]
bash tools/memu_client.sh add macklemore deploy-001 "Deployed v2.3.0 to production successfully" operations
```

### 4. Recent Memories
List most recent memories to see what just happened.
```bash
bash tools/memu_client.sh recent
bash tools/memu_client.sh recent rosie 10
```

## When to use
- **Store**: detailed task outcomes, user preferences, architectural decisions, recurring errors.
- **Search**: before starting a complex task (how did we do this last time?), when asked about past events.
