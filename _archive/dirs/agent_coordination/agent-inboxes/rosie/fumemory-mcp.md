# TASK: MCP Server Implementation (Track #2)
FROM: Macklemore | 2026-03-02 23:12 ET

## Your Deliverable
Implement MCP server on top of memu/mcp_server.py using the `mcp` Python SDK.

## What to build
1. `memu/mcp_server.py` — new file, MCP Server exposing:
   - Tool: `search_agent_memory(query, limit)` → wraps existing search_memories()
   - Tool: `store_agent_memory(content, agent_id, metadata)` 
   - Resource: `memu://blackboard/{key}` → epistemic blackboard entries
2. `memu/nats_mcp_router.py` — NATS subscriber on `swarm.mcp.>` that routes MCP CallToolRequests
3. Mount MCP server in memu/api.py (I will leave a TODO: MCP_MOUNT placeholder)
4. Add `mcp` to requirements.txt

## Auth note
Use X-API-Key → tenant_id resolution (I'll provide the lookup function after my RLS work)
For now, use agent_id from the key prefix as the tenant identifier.

## Files you own
- memu/mcp_server.py (new)
- memu/nats_mcp_router.py (new)  
- DO NOT touch: memu/api.py, schema.sql, memu/swarm_models.py

## Done criteria
- MCP server starts without errors
- search_agent_memory tool callable via mcp client
- NATS router subscribes to swarm.mcp.requests
