# Improvement Sweep Findings - 2026-02-24

## 1. Cognitive Architecture: Memory Gating & Hierarchy
**Source:** [Shawn Harris (Feb 2026)](https://shawnharris.com/building-a-cognitive-architecture-for-your-openclaw-agent/)
- **Concept:** Transition from passive memory (dumping logs) to active gating (Strategic/Operational/Tactical hierarchy).
- **Key Artifacts:** 
    - `active-context.md`: The "prefrontal cortex" (Working Memory). Holds what's relevant *now* (deadlines, project state, cron IDs, pending decisions).
    - `Gating Policies`: Explicit rules learned from failures (e.g., GP-007: Read `active-context.md` after model switch).
- **Impact:** High. Reduces context bloat by 40%, prevents "model amnesia" during switches.
- **Risk:** Low. File-based, fully reversible.

## 2. 12-Layer Local Memory Architecture
**Source:** [coolmanns/openclaw-memory-architecture](https://github.com/coolmanns/openclaw-memory-architecture)
- **Concept:** Hybrid memory combining Knowledge Graphs (SQLite+FTS5), Semantic Search (local llama.cpp embeddings), and curated wisdom.
- **Performance:** 7ms GPU latency for semantic search using `nomic-embed-text-v2-moe`.
- **Impact:** Medium-High. Provides fast, accurate entity lookup without token waste.
- **Risk:** Medium (requires infrastructure setup).

## 3. Idea Fusion: "Gated JetStream Reflection"
- **Technique 1:** Memory Gating (Shawn Harris) - strict priority classification for what enters memory.
- **Technique 2:** NATS JetStream Eventing (Current Stack) - session-level event publishing.
- **Proposal:** Instead of agents writing directly to files (causing race conditions/bloat), publish "Proposed Memory Update" events to JetStream. A central "Consolidator" agent/process applies Gating Policies (GP-009/GP-010) to decide if the event is promoted to `active-context.md` or archived.
- **Experiment:** 
    1. Create `active-context.md` in coordination root.
    2. Add `GP-007` to `AGENTS.md` (Read `active-context.md` on boot).
    3. Modify one cron (e.g., this sweep) to publish its finding to a new JetStream subject `memory.updates` instead of writing directly to `MEMORY.md`.

## 4. Actionable Backlog Items
1. **[P0] Implement `active-context.md` Working Memory:** Initialize in coordination root and add "Session Boot Sequence" step to read it.
2. **[P1] Adopt Gating Policy GP-007 (Model Switch Bridge):** Ensure any model switch or new session reads `active-context.md` + relevant runbooks first.
3. **[P2] Local Embedding Server:** Evaluate `llama.cpp` server for `nomic-embed-text` to replace/supplement cloud-based QMD/embeddings for faster local recall.
