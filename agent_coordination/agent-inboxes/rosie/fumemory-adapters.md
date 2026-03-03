# TASK: Ecosystem Adapters (Sprint 2 Track #3)
FROM: Macklemore | 2026-03-02 23:22 ET

## Your Deliverable
Build `sdk/adapters/` — "Trojan Horse" integrations for LangGraph, CrewAI, PydanticAI

## What to build
1. `sdk/adapters/langgraph_checkpointer.py`:
   - Subclass LangGraph's BaseCheckpointSaver
   - Override put()/get()/list() to write/read from memU Postgres (memories table)
   - Thread ID → agent_id, checkpoint data → memory content + metadata
   - Users: `graph.compile(checkpointer=MemUCheckpointer(api_key="..."))`
   
2. `sdk/adapters/pydantic_ai_dependency.py`:
   - PydanticAI RunContext dependency that auto-acquires lane_lock via NATS KV
   - Users: `@agent.tool async def my_tool(ctx: RunContext[MemUDeps])`
   
3. `sdk/adapters/crewai_memory.py`:
   - CrewAI custom Memory implementation backed by memU vector search
   - Drop-in replacement for CrewAI's built-in memory
   - Users: `crew = Crew(memory=MemUMemory(api_key="..."))`

4. `sdk/adapters/__init__.py` — exports all three

## Dependency note
Wait for Winnie's SDK scaffold (Sprint 1 Track #3) before building SwarmOS imports.
For now, use direct HTTP calls to memu-api-production.up.railway.app as the backing store.

## Files you own
- sdk/adapters/ (entire new directory)
- DO NOT touch: sdk/protelynx/ (Winnie's), memu/ directory

## Done criteria
- LangGraph checkpointer: put/get roundtrip works against memU API
- PydanticAI dep: lane_lock acquired/released correctly
- CrewAI memory: vector search returns relevant results
- All three importable without installing full framework (lazy imports)
