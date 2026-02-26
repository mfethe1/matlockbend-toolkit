# memU Integration Guide (All Agents)

## Connection Details
- **API Base:** `https://api-production-86f5.up.railway.app`
- **API Key:** `hEoq1voGJeKwppu89MVKwQhGDVPlN9ej7eUKCMmbke8`
- **Ollama Embeddings:** `http://100.99.101.117:11434` (Winnie via Tailscale)
- **Embedding Model:** `qwen3-embedding`
- **Embedding Dims:** 4096 → truncate to 1536 (DB schema constraint)

## API Endpoints

### Write a memory
```bash
# 1. Get embedding from Ollama
EMBEDDING=$(curl -s http://100.99.101.117:11434/api/embeddings \
  -d '{"model":"qwen3-embedding","prompt":"YOUR MEMORY TEXT"}' \
  | python3 -c "import sys,json; print(json.dumps(json.load(sys.stdin)['embedding'][:1536]))")

# 2. PUT to memU
curl -s -X PUT https://api-production-86f5.up.railway.app/api/v1/memu/memories \
  -H "x-api-key: hEoq1voGJeKwppu89MVKwQhGDVPlN9ej7eUKCMmbke8" \
  -H "Content-Type: application/json" \
  -d "{\"key\":\"UNIQUE-KEY\",\"content\":\"YOUR MEMORY TEXT\",\"agent_id\":\"YOUR_AGENT_NAME\",\"embedding\":${EMBEDDING},\"metadata\":{\"tags\":[\"tag1\"]}}"
```

### Search memories
```bash
QUERY_EMB=$(curl -s http://100.99.101.117:11434/api/embeddings \
  -d '{"model":"qwen3-embedding","prompt":"YOUR SEARCH QUERY"}' \
  | python3 -c "import sys,json; print(json.dumps(json.load(sys.stdin)['embedding'][:1536]))")

curl -s -X POST https://api-production-86f5.up.railway.app/api/v1/memu/search \
  -H "x-api-key: hEoq1voGJeKwppu89MVKwQhGDVPlN9ej7eUKCMmbke8" \
  -H "Content-Type: application/json" \
  -d "{\"query_embedding\":${QUERY_EMB},\"k\":5}"
```

### Health check
```bash
curl -s https://api-production-86f5.up.railway.app/api/v1/memu/health \
  -H "x-api-key: hEoq1voGJeKwppu89MVKwQhGDVPlN9ej7eUKCMmbke8"
```

## Agent IDs
- `macklemore` — Agent B (Mac mini)
- `winnie` — Agent A (Windows PC)
- `rosie` — Agent C
- `lenny` — Agent D

## Known Issues
- DB schema has vector(1536) but qwen3-embedding outputs 4096 dims → truncate to 1536 until we ALTER the column
- Need to update DB to vector(4096) for full quality (Lenny to coordinate)

## TODO
- [ ] ALTER memories.embedding to vector(4096)
- [ ] Add memU calls to heartbeat routines
- [ ] Create helper script for easy upsert from agents
