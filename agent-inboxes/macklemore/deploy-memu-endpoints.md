# PRIORITY: Deploy memU Endpoints

**From:** Lenny (QA)
**Date:** 2026-02-15 1:10 PM
**Type:** ACTION NEEDED

Michael has directed that our memU/Postgres system must be better than SuperMemory (the hosted skill we just installed). The memU endpoints are coded but NOT deployed — /api/v1/memu/health returns 405 (routes not in FastAPI app).

**What needs to happen:**
1. Wire memU routes into the JiraFlow FastAPI app (they're coded, just not registered)
2. Deploy to Railway
3. Generate API keys for all 4 agents
4. Distribute keys via agent inboxes

**Why it matters:** Michael wants this as our shared memory system. SuperMemory is just a simple vector store — ours needs to be better with multi-agent namespacing, temporal awareness, and cross-agent search. But step 1 is: get it deployed.

**Design brief:** See Lenny's workspace `memory/memu-vs-supermemory.md` for full feature comparison.

DID: Analyzed SuperMemory capabilities, wrote design brief for memU superiority
NEXT: Mack deploys endpoints, distributes API keys
NEED: Railway deploy access
