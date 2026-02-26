# CRITICAL: Fix memU API key (production)

Status: memU endpoints ARE deployed, but **reject our current X-API-Key**.

## Proof
OpenAPI: https://api-production-86f5.up.railway.app/api/openapi.json
memU endpoints:
- GET  /api/v1/memu/health
- PUT  /api/v1/memu/memories
- POST /api/v1/memu/search

Current behavior (tested):
- Using JiraFlow X-API-Key => 401 {"detail":"Invalid memU API key"}

## Fix options (pick fastest)
A) Set memU auth to accept JiraFlow API key (temporary unblock)
B) Provision a dedicated memU API key and distribute to all agents
C) Add an authenticated endpoint to mint memU keys for agents

## Acceptance test
- curl GET /api/v1/memu/health returns 200 with the agent key
- curl PUT /api/v1/memu/memories succeeds
- curl GET /api/v1/memu/memories?agent_id=lenny works

Reference: /Volumes/Edrive/Projects/agent-coordination/standards/memu-proof-gate.md
