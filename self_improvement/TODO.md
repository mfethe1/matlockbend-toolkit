- [ ] PROTOTYPE: Agno "Learning Agent" (persistent memory test). (Harness exists at `self_improvement/prototypes/agno_learning_agent/`; deferred until non-OpenAI provider wiring is added.)

- [ ] CANDIDATE: **SimpleMem** (aiming-lab/SimpleMem) — decide local-only prototype vs adopting service.
- [ ] CANDIDATE: **MemOS** (MemTensor/MemOS) — verify practical library usability.
- [ ] CANDIDATE: **AgeMem / Agentic Memory** (arXiv:2601.01885) — copy STM+LTM action-space ideas.
- [ ] CANDIDATE: **MemoryAgentBench / LongMemEval** — adopt benchmark harness for AR/TTL/LRU/CR.
- [ ] CANDIDATE: **mem0** (mem0ai/mem0) — mine API ergonomics + eval claims.
- [ ] CANDIDATE: **Microsoft Agent Framework Checkpoints** — steal durable checkpoint/resume pattern.

- [ ] NEXT: Prototype local-only mem0-style API (SQLite + embeddings + optional FTS5/BM25), plus SimpleMem-style write normalization (absolute time + coref best-effort).
  - Progress (2026-02-15): scaffold + CRUD + naive search at `self_improvement/prototypes/local_memory_api/`.
  - Progress (2026-02-15): added FTS5 table/triggers + `micro_eval.py` (MATCH+bm25 with LIKE fallback).
  - Progress (2026-02-21): added write normalization hook for relative time tokens (today/tomorrow/yesterday) in `memory_store.py` + eval coverage for normalized retrieval.
  - Progress (2026-02-22): added local deterministic embeddings column (`embedding_json`) + cosine semantic retrieval (`search_semantic`) with micro-eval coverage.
  - Progress (2026-02-22): added feature-flagged embedding provider selector (`MEMORY_EMBED_PROVIDER=local|none`) + constructor-level custom embedding callable.
  - Next: implement remote provider adapter (OpenAI/voyage/etc) behind same flag.

- [ ] ROADMAP: Add autonomy telemetry fields to `self_improvement/tasks.db` (`requires_human`, `human_blocked_seconds`, `initiator`, `owner_agent`) and compute schema-based autonomy KPI.
- [ ] ROADMAP: Normalize trajectory `model_used` IDs to canonical provider/model strings + backfill.
- [x] DONE (2026-02-22): Wired outreach KPI scripts into `outreach/hourly_health_rollup.py` (single-pane hourly health + step status).
- [x] DONE (2026-02-22): Added local memory benchmark gate (`benchmark_gate.py`) with lexical+semantic recall thresholds.
- [ ] ROADMAP: Extend benchmark gate toward MemoryAgentBench/LongMemEval scenarios (AR/TTL/LRU/CR).
- [x] DONE (2026-02-22): Persist hourly outreach KPI snapshots to `outreach/kpi_history.jsonl` via rollup chain.
- [ ] ROADMAP: Apply superstep checkpoint + idempotency wrapper to multi-step cron loops.
- [x] DONE (2026-02-22): Added `outreach/health_alerts.py` and wired alert severity into hourly rollup summary.
- [x] DONE (2026-02-22): Added escalation detector (`outreach/alert_escalation_check.py`) and surfaced `escalate` flag in rollup.
- [x] DONE (2026-02-22): Added KPI trend summarizer (`outreach/kpi_trend_report.py`) over `kpi_history.jsonl` and wired trend into hourly rollup summary.
- [ ] BLOCKER: Rotate/fetch active Railway memU API key (contract probe + header matrix diagnostics both failing with `Invalid X-MemU-Key`).
- [x] DONE (2026-02-22): Added `tools/memu_auth_diagnostics.py` to test header/auth permutations across memU endpoints and auto-write latest diagnostics JSON.
- [x] DONE (2026-02-22): Auto-generate follow-up execution queue via `outreach/hourly_health_rollup.py` chain.
