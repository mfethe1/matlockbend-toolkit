- [ ] CANDIDATE (reviewed 2026-02-24): **SimpleMem** (aiming-lab/SimpleMem) — decide local-only prototype vs adopting service.
- [ ] CANDIDATE (reviewed 2026-02-24): **AgeMem / Agentic Memory** (arXiv:2601.01885) — copy STM+LTM action-space ideas.
- [x] 2026-02-24: Self-healed `tools/memu_client.sh` to auto-fetch memU key from Railway when env vars are missing; fixed `search-text` to hit `/search-text` first (with `/search` fallback) and corrected payload `k`→`limit` for contract compatibility.
- [x] 2026-02-23: Hardened benchmark gates with per-provider delta tolerances (local/openai/voyage pairs) in `self_improvement/prototypes/local_memory_api/benchmark_gate.py` to reduce false regression flags on provider swaps.
- [x] 2026-02-23: Mirrored provider-aware delta tolerances into `benchmark_trend_diff.py` so standalone trend checks match `benchmark_gate.py` logic.
  - Progress (2026-02-15): scaffold + CRUD + naive search at `self_improvement/prototypes/local_memory_api/`.
  - Progress (2026-02-15): added FTS5 table/triggers + `micro_eval.py` (MATCH+bm25 with LIKE fallback).
  - Progress (2026-02-21): added write normalization hook for relative time tokens (today/tomorrow/yesterday) in `memory_store.py` + eval coverage for normalized retrieval.
  - Progress (2026-02-22): added local deterministic embeddings column (`embedding_json`) + cosine semantic retrieval (`search_semantic`) with micro-eval coverage.
  - Progress (2026-02-22): added feature-flagged embedding provider selector (`MEMORY_EMBED_PROVIDER=local|none`) + constructor-level custom embedding callable.
  - Progress (2026-02-23): implemented remote OpenAI embedding adapter behind `MEMORY_EMBED_PROVIDER=openai` (with `MEMORY_OPENAI_API_KEY`, optional model/base URL).
  - Progress (2026-02-23): added provider-level embedding telemetry (`calls`, `latency_ms_total`, `latency_ms_avg`) in `memory_store.py` + surfaced in `micro_eval.py`.
  - Progress (2026-02-23): implemented remote Voyage embedding adapter (`MEMORY_EMBED_PROVIDER=voyage`) with model/base-url env overrides.
  - Progress (2026-02-23): added retrieval quality harness upgrades in `benchmark_gate.py` (hybrid recall + MRR thresholds) to catch ranking regressions.
  - Progress (2026-02-23): benchmark gate now emits timestamped JSON snapshots + `benchmark_snapshots/latest.json` for trend tracking.
  - Progress (2026-02-23): added `benchmark_trend_diff.py` to compare latest two benchmark snapshots and fail on regressions with per-metric deltas.
  - Progress (2026-02-23): integrated trend-diff checks directly into `benchmark_gate.py` and added provider-aware semantic/hybrid gate auto-skip when `MEMORY_EMBED_PROVIDER=none`.

- [ ] ROADMAP: Add autonomy telemetry fields to `self_improvement/tasks.db` (`requires_human`, `human_blocked_seconds`, `initiator`, `owner_agent`) and compute schema-based autonomy KPI.
- [ ] ROADMAP: Normalize trajectory `model_used` IDs to canonical provider/model strings + backfill.
- [x] 2026-02-24: TODO hygiene pass — verified active queue has no duplicate completed items; kept only two open memory candidates + roadmap items.
- [x] 2026-02-25: TODO hygiene pass — rechecked active queue for stale/redundant items; no duplicates found, open candidates remain current and actionable.

- [x] 2026-02-24: Added fallback delivery-recovery evidence samples (when run-id missing) in `agents/macklemore/scripts/cron_health_check.sh` so warning-only states include actionable log lines.
- [x] 2026-02-24: Added embedded API rate-limit signal tracking + warn/error thresholds in `agents/macklemore/scripts/cron_health_check.sh` to surface provider saturation before cron hard-fails.
- [x] 2026-02-24: Added node-log platform signal detection in `agents/macklemore/scripts/cron_health_check.sh` for node host ETIMEDOUT storms + fatal missing module (`openclaw/node_modules/ignore/index.js`).
- [x] 2026-02-25: Added model alias self-heal for `claude-sonnet-4-6` in `agents/macklemore/scripts/cron_health_check.sh` to prevent fallback-to-default model rewrites when shorthand appears in cron payloads.
- [x] 2026-02-24: Fixed stale memU smoke-test add payload contract in `tools/memu_smoke_test.py` (`text`→`content` + metadata source namespace), then revalidated prod memU `/add` + `/search-text` end-to-end.
- [x] 2026-02-24: Self-healed `scripts/memu_qa_gate.py` key loading (env → Railway service vars → `SECRETS.md`) so `/add` auth no longer fails with stale local keys; verified gate passes with `key_source=railway:variables:api`.

## Completed (archived)
- [x] 2026-02-24: Reduced cron false-positive noise by splitting unresolved Telegram `chat_not_found` vs remapped legacy-alias hits in `agents/macklemore/scripts/cron_health_check.sh`.
- [x] 2026-02-23: cron health check hardened with 20s timeout + graceful fallback in `agents/macklemore/scripts/cron_health_check.sh` to prevent loop hangs.
- [x] 2026-02-23: memU auth self-healed via Railway var auto-fetch in `tools/memu_auth_diagnostics.py` (X-MemU-Key verified).
- [x] 2026-02-23: memU diagnostics now auto-degrade after first 429 to prevent endpoint hammering while preserving auth-health signal.
- [x] 2026-02-23: removed stale MemOS candidate TODO (already assessed in prior discovery docs) to reduce redundant queue noise.
- [x] 2026-02-23: removed stale deferred Agno TODO item from active queue; kept focus on shippable memory upgrades.
- [x] 2026-02-22..23: Outreach KPI rollup + alerts/escalation + ops score/trends + memU auth diagnostics shipped.
- [x] 2026-02-24: Verified memU `/search-text` production fix (200 OK with auth via `X-MemU-Key`) using `tools/memu_auth_diagnostics.py` + `tools/guardian_healthcheck.py`; removed degraded assumption and closed tracking item.
- [x] 2026-02-24: Removed stale MemoryAgentBench/LongMemEval candidate from active TODO (benchmark harness already operational).
