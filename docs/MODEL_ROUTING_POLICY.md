# Model Routing Policy

> **Canonical policy: `docs/model-policy-block.md`. Live model versions: `docs/MODEL_CATALOG.md` (SSOT).**
> **Version pins in this file are FORBIDDEN.** Resolve current models live:
> `python3 scripts/model_latest.py` (latest per role + benchmark rank/ELO verification).

## Core Principle
Use the right model for the right task. Don't run everything through the most expensive frontier model. **Always use the latest stable model of the right class, verified by benchmark.**

## Roles (resolved live — see SSOT)

| Tier | Role | Reach for |
|------|------|-----------|
| Tier 1 | **Frontier** (`frontier`) | Orchestration, multi-step planning, code review needing deep judgment, security-sensitive decisions, irreversible actions. Claude Opus 5-class. |
| Tier 2 | **Balanced** (`balanced`) | Main agent sessions, background agents, synthesis, self-improvement, morning briefing, cron that needs reasoning. Claude Sonnet 5-class. |
| Tier 2b | **Cheap-strong** (`cheap-strong`) | Daily drivers, high-volume cheap reasoning where quality still matters. deepseek-v4-flash-0731. |
| Tier 3 | **Cheap/fast** (`fast`, `glm`, `gemini`, local) | Email labeling/triage, health pings, status updates, pass/fail checks, log parsing. No synthesis needed. |
| Bulk | **Kimi-bulk** (`kimi-bulk`) | Swarming, parallel research, huge-context RAG, high-token loops (5–8x cheaper than frontier). kimi-k3. |

## Rules

1. **Never pin a model version.** Reference a role; resolve via `model_latest.py`. Escalate in the SSOT, not in routing docs.
2. **Best-per-task, not biggest.** Use the cheapest role that demonstrably does the job. Default to balanced/cheap-strong; escalate to frontier only when reasoning depth is required.
3. **Verify performance before adopting.** Check the benchmark rank/ELO column from `model_latest.py`; don't switch to a worse-verified model for the task class.
4. **Provider of record = OpenRouter** (`OPENROUTER_API_KEY`). Prefer OAuth-authenticated providers (Codex OAuth) when possible to maximize subscription utilization.
5. **Cron** — pin one known-good primary + one explicit fallback per job class (verified 2026-08-08). Prefer a visible failure over silent substitution. No time-slot rotation.
6. **Sub-agent threshold: 10 seconds** — any task expected to take >10s of compute should be delegated to a sub-agent to unblock the main agent immediately.

## Context Window Discipline

Long sessions re-read full history on every call — this directly drives API cost:
- **Start fresh sessions for unrelated topics.** Don't chain context across days.
- **Topic threading:** Use separate Telegram topics/groups per concern (infra, trading, coding projects, self improvement).
- **Agents:** Never load entire BACKLOG.md into context — read only the sections needed.