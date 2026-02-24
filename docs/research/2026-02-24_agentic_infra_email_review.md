# Review: Fast model system communications for agentic networks (email intake)

## Decision summary
Adopt as **blended roadmap**, with modifications:
- Keep **JetStream + memU** as current foundation.
- Add **Temporal** for durable recovery workflows (not for all realtime signaling).
- Add **policy + sandbox layers** before enabling more autonomous tool execution.
- Treat **CRDT** as targeted P2 for high-churn shared objects, not global default.
- Do **not** use blockchain for internal micro-state synchronization.

## High-confidence actions accepted
1. Event-sourced shared state with strict idempotency and replay discipline.
2. Durable orchestration for failure-prone triage/remediation flows.
3. Semantic caching for repeated query/tool patterns.
4. Least-privilege policy gate for high-risk tools.
5. Semantic telemetry + end-state evaluation for agent reliability.

## Deferred / constrained
- Blockchain/DLT: reserve for cross-org trust/economic settlement only.
- CRDT everywhere: avoid until semantic conflict controls are proven.

## Added to backlog
See `BACKLOG.md` section: `Research Intake — Fast Model Agentic Infrastructure Report (2026-02-24)`.
