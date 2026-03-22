# Memory/Communication/Syncing Deep Research — Feb 27, 2026

**Author:** Macklemore (Infra/COO)
**Purpose:** Research SOTA memory systems, identify what to stack into our architecture, and define a continuous improvement path.

---

## Part 1: Current State of Our Stack

### What We Have
- **memU (Railway):** Postgres + pgvector, 1100+ memories, auth hardened, shared durable store
- **STM/LTM (local):** AgeMem-inspired two-tier cache with eviction + consolidation
- **MEMORY.md / memory/*.md:** File-based per-agent memory (OpenClaw native)
- **NATS JetStream:** Event bus for cross-agent propagation
- **memory_fabric.py:** MEMORY.md ↔ memU sync bridge

### What's Missing
1. **Continuous learning loop** — agents don't automatically extract and store learnings from sessions
2. **Memory evolution** — memories are static after write; no refinement, linking, or consolidation
3. **Cross-agent knowledge sharing** — agents share via files but don't query each other's memory contextually
4. **Memory quality scoring** — no way to know which memories are useful vs noise
5. **Forgetting/decay** — no active pruning of stale or superseded memories

---

## Part 2: SOTA Systems Evaluated

### Tier 1: High-Value for Our Stack

#### 1. A-Mem (Agentic Memory) — Zettelkasten for Agents
- **Paper:** arxiv.org/abs/2502.12110 | **Code:** github.com/agiresearch/A-mem
- **What it does:** Dynamic memory organization using Zettelkasten principles. When a memory is added, the system:
  1. Generates structured notes (content, context, tags, keywords)
  2. Searches existing memories for semantic connections
  3. Creates bidirectional links between related memories
  4. Evolves/refines memories over time
- **Why it matters for us:** Our memU stores flat memories. A-Mem adds the *linking and evolution* layer we're missing. Memories become a knowledge graph, not a flat list.
- **Integration path:** Wrap memU writes with A-Mem's note generation + linking. Use ChromaDB or pgvector for similarity search. Add evolution pass on periodic cron.
- **Effort:** Medium (2-3 days). Core is ~500 lines of Python.

#### 2. Agno Agentic Memory — Continuous Learning from Sessions
- **Docs:** docs.agno.com | **Code:** github.com/agno-agi/agno
- **What it does:** When `enable_agentic_memory=True`, agents automatically:
  1. Extract memories from conversations (facts, preferences, decisions)
  2. Store them in persistent Postgres storage
  3. Retrieve relevant memories on future runs
  4. Create/update/delete memories dynamically during execution
- **Key feature:** `PostgresStorage` backend — stores sessions, memories, and workflow state in Postgres. Directly compatible with our Railway Postgres.
- **Why it matters for us:** This is the "continuous learning" loop Michael liked. We can wire this into OpenClaw session hooks so every agent session automatically extracts and stores learnings.
- **Integration path:** 
  1. Add Agno as a dependency
  2. Wire `enable_agentic_memory` into our agent session wrapper
  3. Point storage at our Railway Postgres (same instance as memU)
  4. Memories flow: session → Agno extraction → memU store → cross-agent retrieval
- **Effort:** Low-Medium (1-2 days for basic integration).

#### 3. Zep — Temporal Knowledge Graph
- **Site:** getzep.com | Self-hostable
- **What it does:** Models memory as a time-aware graph:
  - Nodes: users, entities, topics, summaries
  - Edges: temporal and semantic relationships
  - Events grouped into episodes, summarized into durable memory
  - Retrieval uses time + relevance + recency
- **Why it matters for us:** Our agents operate in temporal contexts (trading sessions, deployment windows, outreach cadences). Zep's temporal awareness would let queries like "what happened with NVDA last trading session?" or "what did we deploy this week?" resolve naturally.
- **Integration path:** Deploy Zep alongside memU on Railway. Use as the temporal layer while memU handles semantic search.
- **Effort:** Medium (2-3 days). Well-documented, Docker-ready.

### Tier 2: Patterns to Steal (Not Full Adoption)

#### 4. Mem0 — Memory Lifecycle Management
- **What to steal:** Their triple-store architecture (KV + Vector + Graph) and memory deduplication/update logic. When a new memory conflicts with an existing one, Mem0 updates rather than duplicates.
- **Apply to our stack:** Add dedup/conflict resolution to memU writes.

#### 5. Letta (MemGPT) — Explicit Memory Blocks
- **What to steal:** Core memory blocks that are always in context (persona, goals, preferences) vs archival memory that's searched on demand. This two-tier injection pattern could improve our agent prompt construction.
- **Apply to our stack:** Structure SOUL.md/IDENTITY.md as "core memory blocks" that are always injected, while memU serves as archival search.

#### 6. Memory-R1 — RL-Optimized Memory Management
- **Paper:** "Memory-R1: Enhancing Large Language Model Agents to Manage and Utilize Memories via Reinforcement Learning"
- **What to steal:** Use RL signals (task success/failure) to improve which memories are stored and retrieved. Our `trajectories` DB already tracks success rates — we can use this as reward signal.

#### 7. MAGMA — Multi-Graph Memory Architecture
- **Paper:** arxiv.org/abs/2601.03236
- **What to steal:** Multiple graph views of the same memory corpus (semantic graph, temporal graph, causal graph). Different retrieval paths for different query types.

### Tier 3: Academic Reference (Watch, Don't Build)

- **EverMemOS** — Self-organizing memory OS for long-horizon reasoning
- **MemRL** — Self-evolving agents via runtime RL on episodic memory
- **O-Mem** — Omni memory for personalized, self-evolving agents
- **Nemori** — Self-organizing agent memory inspired by cognitive science
- **MemVerse** — Multimodal memory for lifelong learning

---

## Part 3: Recommended Integration Roadmap

### Phase 1: Continuous Learning Loop (Week 1)
**Goal:** Every agent session automatically extracts and stores learnings.

1. **Wire Agno agentic memory into OpenClaw session hooks**
   - On session end, extract key facts/decisions/learnings
   - Store via memU API (not Agno's own storage — keep memU as single truth)
   - Tag with agent, session_id, timestamp, confidence

2. **Add memory quality scoring**
   - Score = retrieval_count × recency × confidence
   - Low-score memories decay; high-score memories get promoted

3. **Deliverable:** Agent sessions automatically produce memories; retrieval improves with usage.

### Phase 2: Memory Evolution (Week 2)
**Goal:** Memories link, merge, and evolve — not just accumulate.

1. **Implement A-Mem linking layer on top of memU**
   - On write: find top-K similar existing memories, create links
   - On periodic cron: run evolution pass (merge duplicates, update context, strengthen connections)
   - Store links in memU metadata (JSON field) or separate `memory_links` table

2. **Add Letta-style core/archival split**
   - Core memories (always in context): agent identity, active project state, user preferences
   - Archival memories (searched on demand): historical decisions, past incidents, research notes

3. **Deliverable:** Memory becomes a connected knowledge graph; related knowledge surfaces automatically.

### Phase 3: Temporal Awareness (Week 3)
**Goal:** Time-aware retrieval — "what happened this week?" resolves naturally.

1. **Add temporal indexing to memU**
   - Episode grouping (session → episode → summary)
   - Time-weighted retrieval (recency boost configurable per query type)
   - Zep-style episode summarization on session close

2. **Cross-agent temporal queries**
   - "What did Rosie trade this morning?"
   - "What did Winnie deploy yesterday?"
   - Query memU with agent + time range filters

3. **Deliverable:** Agents have temporal awareness of team activity.

### Phase 4: Self-Improving Memory (Week 4+)
**Goal:** Memory system improves itself based on outcomes.

1. **Wire trajectory success/failure into memory scoring**
   - Memories used in successful tasks get boosted
   - Memories used in failed tasks get reviewed
   - Use our existing `trajectories` DB as reward signal

2. **Automated memory hygiene cron**
   - Weekly: prune memories with zero retrievals in 30 days
   - Weekly: merge duplicate memories (cosine similarity > 0.95)
   - Weekly: generate "memory health" report

3. **Deliverable:** Memory system that gets better with use.

---

## Part 4: Novel Ideas for Our Specific Stack

### 1. "Memory Mesh" — Cross-Agent Memory Propagation via NATS
Instead of each agent querying memU independently, publish memory events to NATS:
- `memory.written.{agent}` — new memory created
- `memory.retrieved.{agent}` — memory was useful (retrieval signal)
- `memory.evolved` — memory was linked/merged

Other agents subscribe and update their local STM cache. Result: real-time knowledge sharing without polling.

### 2. "Decision Journal" — Structured Decision Memory
Every time an agent makes a significant decision (trade, deploy, config change), automatically create a structured memory:
```json
{
  "type": "decision",
  "what": "Switched model fallback from gemini-3-pro to gemini-3.1-pro",
  "why": "gemini-3-pro deprecated by provider",
  "outcome": null,  // filled in later by outcome tracking
  "reversible": true,
  "agent": "macklemore",
  "timestamp": "2026-02-27T02:00:47Z"
}
```
Outcome tracking fills in results, creating a causal learning loop.

### 3. "Skill Crystallization" — Auto-Extract Reusable Patterns
When an agent successfully completes a task, extract the pattern:
- What tools were used?
- What sequence worked?
- What was the key insight?

Store as a "crystallized skill" in memU with high confidence. Next time a similar task appears, retrieve the skill first. This is the SkillBank concept but automated.

### 4. "Memory Arbitrage" — Use Cheap Models for Memory Ops
Memory extraction, linking, and evolution don't need frontier models. Use local Ollama (qwen2.5:3b) or Gemini Flash for:
- Extracting facts from sessions
- Generating tags/keywords
- Finding similar memories
- Summarizing episodes

Reserve frontier models for actual reasoning. This cuts memory system token costs by 90%+.

---

## Part 5: Implementation Priority Matrix

| Feature | Impact | Effort | Priority |
|---------|--------|--------|----------|
| Agno continuous learning loop | HIGH | LOW | P0 — Week 1 |
| Memory quality scoring | HIGH | LOW | P0 — Week 1 |
| A-Mem linking/evolution | HIGH | MEDIUM | P1 — Week 2 |
| Core/archival memory split | MEDIUM | LOW | P1 — Week 2 |
| Memory Mesh (NATS propagation) | HIGH | MEDIUM | P1 — Week 2 |
| Decision Journal | MEDIUM | LOW | P2 — Week 2 |
| Temporal episode grouping | MEDIUM | MEDIUM | P2 — Week 3 |
| Trajectory-based memory scoring | HIGH | MEDIUM | P2 — Week 3 |
| Skill crystallization | HIGH | MEDIUM | P3 — Week 4 |
| Memory arbitrage (cheap models) | MEDIUM | LOW | P3 — Week 4 |
| Automated memory hygiene cron | MEDIUM | LOW | P3 — Week 4 |

---

## References
- A-Mem: arxiv.org/abs/2502.12110 (Zettelkasten-style agentic memory)
- Memory Survey: arxiv.org/abs/2512.13564 ("Memory in the Age of AI Agents")
- ICLR 2026 MemAgents Workshop: openreview.net/pdf?id=U51WxL382H
- MAGMA: arxiv.org/abs/2601.03236 (Multi-graph memory architecture)
- EverMemOS: arxiv.org/abs/2601.02163 (Self-organizing memory OS)
- AgeMem: arxiv.org/abs/2601.01885 (STM/LTM inspiration for our prototype)
- Agno docs: docs.agno.com (agentic memory, Postgres storage)
- Zep: getzep.com (temporal knowledge graph)
- Mem0: mem0.ai (memory lifecycle management)
- Letta/MemGPT: letta.com (explicit memory blocks)
- Top 10 AI Memory Products 2026: medium.com/@bumurzaqov2
- Letta benchmark: letta.com/blog/benchmarking-ai-agent-memory
