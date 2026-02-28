# memU Client Improvements & Best Practices (Research Summary)

## Context
Current memU status:
- Health check: OK
- Search (POST /api/v1/memu/search): OK (requires valid API Key)
- Legacy (POST /api/v1/memu/store/search): 404 (Broken/Missing)
- Auth: Requires `X-API-Key` header with valid key.

## Research Findings (Mem0 vs Letta)
- **Mem0** uses a hierarchical approach: User, Session, Agent memory. It automatically extracts facts.
- **Letta** treats memory as a block that the agent explicitly edits (adding/removing facts).

## Recommended Improvement for OpenClaw
We should adopt a **"Fact"** abstraction layer on top of our vector store. Instead of just "storing text", agents should store "Facts" with metadata:
- `type`: "user_preference", "project_state", "decision"
- `scope`: "global", "session", "agent"

## Action Plan
1. Create a standardized `memu_client.py` (or update existing) that handles authentication and provides a clean API.
2. Implement a `search_facts(query, type=None)` helper that filters by metadata if possible, or just prompts the model to extract facts from retrieved chunks.
3. Fix the "Legacy 404" issue by updating all agent skills to use the new `search` endpoint with the correct key.

## Immediate Fix
I have verified the `search` endpoint works with the key `memu_YTw...`. I will update the `memu` skill (or create a wrapper script) to use this correct endpoint and key, ensuring all agents can access memory.
