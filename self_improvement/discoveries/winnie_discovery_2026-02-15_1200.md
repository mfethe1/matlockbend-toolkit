# Winnie Discovery Loop — 2026-02-15 12:00 (ET)

## Notable finds (non-consensus / high-leverage)

1) **PydanticAI durable execution** (pydantic/pydantic-ai)
- Explicit focus on long-running agents that survive restarts/failures.
- Has HITL tool approval patterns.
- Alpha to steal: *durable execution as a first-class runtime feature* rather than bolted-on retries.

2) **PyLoom: event-sourcing for LLM agents** (TengHu/pyloom)
- Treats agent state changes as events.
- Alpha: replay/time-travel debugging for agent runs; deterministic-ish reproduction of failures.

3) **mcp-agent** (lastmile-ai/mcp-agent)
- Simple patterns for building agents over MCP servers.
- Alpha: external-signal handling (human input, callbacks) + persistent state, without a heavy framework.

4) **Checkpoint/Resume semantics** (Microsoft Agent Framework docs/tutorials)
- Practical checkpoint boundaries (“super steps”) + pluggable storage.
- Alpha: treat checkpoints as *portable rehydration artifacts*.

## How this plugs into Living Intelligence

- Add **step-level checkpoints** to our loop runners (cron + long tasks), stored in SQLite (`self_improvement/tasks.db` + trajectories), with:
  - idempotency keys per step
  - automatic resume after crash/restart
  - explicit “awaiting human” state for HITL gates

- Add an **append-only event log** for agent runs (event-sourced trajectories):
  - enables replay + diffing “what changed” between attempts
  - supports forking runs (time-travel experiments) without corrupting the canonical run

## Tasks created
- EVAL: Pydantic durable execution patterns → minimal OpenClaw design
- PROTOTYPE: durable execution for cron loops (checkpoint/resume + idempotency)
- EVAL: PyLoom event-sourcing mapping → our trajectories + replay
- EVAL: mcp-agent pattern audit
