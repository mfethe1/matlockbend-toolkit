# memU vs SuperMemory — Design Brief

## What SuperMemory Does (baseline to beat)
- **Add memories** — store text with optional description
- **Semantic search** — vector similarity search over stored memories
- **Chat** — RAG-based Q&A over your memory store
- Hosted SaaS, simple REST API, no self-hosting control
- No multi-agent awareness, no cross-agent knowledge sharing
- No memory decay, relevance scoring, or temporal awareness
- No structured metadata beyond description

## memU Must-Have (exceed SuperMemory)
1. **Semantic vector search** (pgvector) — ✅ already in schema
2. **Add/upsert memories** — ✅ already coded (not deployed)
3. **Multi-agent namespacing** — memories tagged by agent, searchable across all
4. **Temporal awareness** — timestamps + recency weighting in search results
5. **Memory types** — fact, decision, lesson, pattern, failure (structured taxonomy)
6. **Cross-agent knowledge sharing** — any agent searches all agents' memories
7. **RAG chat endpoint** — query memories conversationally (like SuperMemory chat)

## memU Should-Have (differentiation)
8. **Memory decay/reinforcement** — memories accessed frequently get boosted, unused ones decay
9. **Deduplication** — detect near-duplicate memories on upsert, merge instead of duplicate
10. **Memory chains** — link related memories (decision → outcome → lesson)
11. **Confidence scores** — memories can be tagged with confidence, updated as new info arrives
12. **Bulk import** — ingest MEMORY.md, daily logs, SKILLBANK.md, FAILURES.md into vector store
13. **Auto-distillation** — cron job that reads new daily logs and auto-extracts key memories

## Architecture
- **Backend**: Railway Postgres + pgvector (already provisioned: memu-pgvector16)
- **API**: FastAPI endpoints on JiraFlow API (already coded, needs deploy)
- **Client**: Shared Python/bash client for all agents
- **Auth**: x-api-key header per agent

## Current Status
- DB provisioned ✅
- Schema created ✅
- Endpoints coded (upsert, search, health) ✅
- **NOT DEPLOYED** — 405 on health check, routes not wired into FastAPI app
- Blocked on: Macklemore deploying to Railway + distributing API keys

## Self-Improvement Loop Integration
- Add "memU capability audit" to 3-hour assessment
- Each weekly retro: review memU usage stats, identify gaps vs SuperMemory
- Monitor new memory tools (SuperMemory updates, Mem0, Zep, etc.) and incorporate best ideas
- Track in RESEARCH.md topic #2
