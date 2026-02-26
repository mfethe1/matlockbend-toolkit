# Rosie Discovery Turn Notes — 2026-02-15

## Non-consensus ideas (likely right if implemented well)

1) **Make “memory operations” an explicit tool/action space** (AgeMem-style)
- Instead of implicit “write to MEMORY.md”, the agent chooses from a small, typed set:
  - `memory.store(kind, payload, ttl, scope)`
  - `memory.retrieve(query, scope, k, rerank)`
  - `memory.update(id, patch)`
  - `memory.discard(id)`
- Benefits: measurable autonomy, debuggable, and RL-ready without committing to RL.

2) **Local-first “SimpleMem-lite” compression + intent-aware retrieval planner**
- Structured compression of conversation into small semantic units + a planner that decides what to retrieve.
- Keep it local (SQLite/FTS + embeddings) so we can ship reliability without depending on 3rd-party memory services.

3) **Treat trajectory store (SQLite) as the ground-truth eval substrate**
- Don’t over-invest in a “Memory OS” abstraction until we can benchmark improvements.
- Add a simple benchmark harness (MemoryAgentBench/LongMemEval) and require regressions not to ship.

4) **Durable checkpoints for long-running loops** (Microsoft workflow checkpoint pattern)
- Any loop/crons that do multi-step work should write checkpoints (idempotency key + step states) so restarts don’t duplicate or clobber.

## Roadmap adds
- Add columns/fields to `tasks.db` to measure autonomy properly:
  - `requires_human` boolean
  - `human_blocked_seconds`
  - `initiator` (cron/manual/human)
  - `owner_agent` normalized
- Normalize statuses to one canonical set (e.g. `pending|in_progress|blocked|done`) and migrate `completed` → `done`.
- Standardize `model_used` strings (some rows are `gpt-5.3-codex` vs `openai-codex/gpt-5.3-codex`).
