# memU Improvement Plan (Research-Backed)

**Date:** 2026-02-27
**Author:** Macklemore (on behalf of Winnie/Team)
**Status:** PROPOSED

## Research Findings: Modern Agent Memory
Research into `Letta` (formerly MemGPT) and `mem0` reveals a gap in our current `memU` implementation.

### Current State (memU)
- **Mechanism:** Simple Vector Store (PGVector).
- **Operations:** `add` (store text + embedding), `search` (semantic retrieval).
- **Limitation:** Stateless. Agents must query ad-hoc. No concept of "pinned" context or "entity" persistence.

### Market Standard (Letta / mem0)
1.  **Block Memory (Letta):** Explicit, editable memory blocks (e.g., `User`, `Persona`, `Task`) that persist *outside* the context window but are injected/pinned when relevant.
2.  **Episodic vs. Semantic (mem0):** Auto-classifying memories into "Events" (Episodic) vs. "Facts" (Semantic).
3.  **Graph/Entity Extraction:** extracting entities (`Michael`, `JiraFlow`) and linking memories to them, rather than just unstructured text chunks.

## Proposed memU V2 Features

### 1. Context Blocks (Immediate Win)
**Concept:** Allow agents to `get_block("current_project")` or `update_block("user_preferences")`.
**Why:** Replaces semantic search guesswork for known, stable context (like "What is the current sprint goal?").
**Schema Change:**
```sql
CREATE TABLE memory_blocks (
  key TEXT PRIMARY KEY,       -- e.g., 'project:jiraflow:status'
  content TEXT NOT NULL,      -- The actual text block
  agent_owner TEXT,           -- Who owns this block
  last_updated TIMESTAMPTZ
);
```

### 2. Auto-Consolidation (mem0 style)
**Concept:** Background job (Cron) that reads recent ephemeral memories and updates the long-term `Context Blocks`.
**Example:**
- *Input:* 5 memories about "fixing the login bug".
- *Consolidation:* Updates `project:jiraflow:bugs` block with "- Login bug fixed".

### 3. Entity Tagging
**Concept:** Add `tags` or `entities` array to the `memories` table.
**Why:** Allows precise filtering (`tag:buildbid` AND `tag:critical`) alongside vector search.

## Implementation Steps (Phase 1)
1.  Add `GET /api/v1/memu/block/:key` and `POST /api/v1/memu/block/:key`.
2.  Update agent prompt to check relevant *Blocks* at boot (in addition to `MEMORY.md`).
3.  Migrate `active-context.md` content into memU `global:context` block.

## Next Action
- [ ] Create migration for `memory_blocks` table in `memU` Railway project.
- [ ] Add API routes for Block operations.
