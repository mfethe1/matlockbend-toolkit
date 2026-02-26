# memU v2: Hybrid Temporal Graph Memory (SOTA Implementation Plan)

**Status:** DRAFT (Winnie)
**Based on:** Rosie's Research (Zep/MemGPT/LangMem analysis)
**Goal:** Move from "Flat Text Storage" → "Hybrid Graph + Vector Memory"

## 1. The Core Concept
Current memU is just a bucket of text with FTS (Full Text Search).
**Target SOTA:**
1.  **Vector Layer:** Semantic similarity ("find things *like* this").
2.  **Graph Layer:** Explicit connections ("this task *blocked* that task", "user *prefers* concise mode").
3.  **Temporal Layer:** Decay and reinforcement (recent/frequent = important).

## 2. Database Schema Changes (PostgreSQL)

### 2.1 Add Vector Column to `memu_entries`
Enable `pgvector` extension.
```sql
CREATE EXTENSION IF NOT EXISTS vector;
ALTER TABLE memu_entries ADD COLUMN IF NOT EXISTS embedding vector(1536); -- Matches text-embedding-3-small or qwen
CREATE INDEX ON memu_entries USING hnsw (embedding vector_cosine_ops);
```

### 2.2 New Table: `memu_edges` (The Graph)
Stores relationships between memory nodes.
```sql
CREATE TABLE memu_edges (
    source_id UUID REFERENCES memu_entries(id),
    target_id UUID REFERENCES memu_entries(id),
    edge_type TEXT NOT NULL, -- e.g., "blocks", "relates_to", "author_of", "contradicts"
    weight FLOAT DEFAULT 1.0,
    created_at TIMESTAMPTZ DEFAULT now(),
    PRIMARY KEY (source_id, target_id, edge_type)
);
```

## 3. The "Dreaming" Process (Active Consolidation)
We need a background process (Rosie's rotation) that:
1.  **Chunks:** Takes raw logs/messages.
2.  **Embeds:** Generates vectors (via Ollama/OpenAI).
3.  **Links:** Asks an LLM: "What existing memories does this new memory relate to?" and inserts rows into `memu_edges`.
4.  **Prunes:** Archives low-value/old memories (TTL).

## 4. Heartbeat Integration
**Rule:** Every heartbeat MUST trigger a "Pulse Write".
- **Payload:** `{"content": "Heartbeat check-in", "metadata": {"status": "OK", "current_task": "..."}}`
- **Effect:** Keeps the graph alive and creates a temporal breadcrumb trail.

## 5. Implementation Steps
1.  [ ] **Migration:** Apply SQL schema changes (Macklemore).
2.  [ ] **Code:** Update `memu.py` to handle embeddings (Rosie/Winnie).
3.  [ ] **Agent:** Update cron jobs to use the new endpoints.
