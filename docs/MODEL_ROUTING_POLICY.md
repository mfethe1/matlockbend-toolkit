# Model Routing Policy

_Based on video: "Optimizing OpenClaw Architecture and Workflows" (2026-03-18)_

## Core Principle
Use the right model for the right task. Don't run everything through the most expensive frontier model.

## Routing Tiers

### Tier 1 — Frontier (orchestration, planning, complex reasoning)
**Models:** `anthropic/claude-sonnet-4-6`, `anthropic/claude-opus-4-6`, `openai-codex/gpt-5.4`
**Use for:**
- Main chat sessions (Michael → agent)
- Multi-step planning and orchestration
- Code review requiring deep judgment
- Security-sensitive decisions
- BuildBid BB-REVIEW pipeline
- Any task with irreversible consequences

### Tier 2 — Mid-tier (background agents, synthesis, self-improvement)
**Models:** `google/gemini-3.1-pro-preview`, `openai-codex/gpt-5.3-codex-spark`
**Use for:**
- Hourly self-improvement loops (Mack, Winnie, Rosie)
- Research synthesis and summarization
- Content generation (rareagent.work reports)
- Morning briefing + weekly planning
- iOS upstream sync, edrive sync
- Any cron job that doesn't need opus-level reasoning

### Tier 3 — Cheap/Fast (repetitive, lightweight monitoring)
**Models:** `google/gemini-3.1-pro-preview` (free tier via Google auth), local Ollama `qwen2.5:3b`
**Use for:**
- Email labeling / triage signals
- Health check pings (circuit breakers, watchdogs)
- Status file updates
- Simple pass/fail checks with no synthesis needed

## Rules

1. **Never use opus for a task that sonnet handles correctly.** Default to sonnet, escalate to opus only when reasoning depth is demonstrably required.
2. **Cron jobs default to gemini or sonnet** — never opus unless explicitly needed (BB-REVIEW Day 4, security audits).
3. **Overnight compute** — schedule heavy jobs (weekly digest, model leaderboard update, content refresh) to off-peak hours (10 PM – 7 AM ET) to preserve daytime quota windows.
4. **Subscription utilization** — prefer OAuth-authenticated providers (Google antigravity, OpenAI Codex OAuth) over raw API key billing when possible.
5. **Sub-agent threshold: 10 seconds** — any task expected to take >10s of compute should be delegated to a sub-agent to unblock the main agent immediately.

## Prompt Files Per Model

Different models penalize different prompt patterns. Maintain model-specific prompt guidance:

- **Claude (sonnet/opus):** Works well with XML tags, clear instruction hierarchy, no all-caps. Negative instructions are fine.
- **Gemini:** Prefers concise framing, handles markdown well, avoid overly long system prompts.
- **GPT-5/Codex:** Handles all-caps emphasis, responds well to step-numbered tasks, tolerates longer context.

When writing cron job prompts that target a specific model, follow that model's best practices.

## Notification Batching Policy

Per video guidance — three alert tiers to reduce fatigue:

| Priority | Trigger | Delivery |
|----------|---------|----------|
| **P0 — Immediate** | Production down, auth failure, billing cap hit, security incident | Direct Telegram DM within 60s |
| **P1 — Hourly digest** | Test failures, cron errors, deployment issues, revenue blockers | Batched into hourly summary |
| **P2 — 3-hour digest** | Self-improvement findings, non-critical BACKLOG updates, routine health checks | Batched into 3h summary |

Agents should NOT send individual P1/P2 messages. Instead, append to a digest buffer and let the digest cron flush it.

## Context Window Discipline

Long sessions re-read full history on every call — this directly drives API cost:
- **Start fresh sessions for unrelated topics.** Don't chain context across days.
- **Topic threading:** Use separate Telegram topics/groups per concern (infra, trading, coding projects, self improvement).
- **Agents:** Never load entire BACKLOG.md into context — read only the sections needed.
