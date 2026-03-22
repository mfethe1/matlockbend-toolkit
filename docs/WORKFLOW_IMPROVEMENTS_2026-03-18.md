# Workflow Improvements — 2026-03-18

_Source: YouTube "Optimizing OpenClaw Architecture and Workflows" — reviewed and implemented by Lenny_

These improvements extend `AGENTS.md` and `SOUL.md`. They are authoritative and should be followed by all agents.

---

## 1. Sub-Agent Delegation Threshold

**Rule:** Any task expected to take >10 seconds of compute should be delegated to a sub-agent to unblock the main agent immediately.

> "By delegating to a sub-agent, you are unblocking your main agent." — video

- Don't hold the main session hostage waiting for a 2-minute API call.
- Spawn, report back asynchronously. Main agent stays responsive.
- This applies to: multi-step API calls, code generation, research synthesis, test runs, deployments.

---

## 2. Model Routing Policy

See `docs/MODEL_ROUTING_POLICY.md` for full tier definitions. Summary:

| Tier | Models | Use for |
|------|--------|---------|
| Frontier | sonnet, opus, gpt-5.4 | Main chat, orchestration, irreversible decisions |
| Mid-tier | gemini, codex-spark | Hourly crons, synthesis, research, self-improvement |
| Cheap/fast | gemini (free), qwen2.5:3b local | Health pings, watchdogs, pass/fail checks |

**Never burn opus on a monitoring heartbeat. Never use gemini-flash for security decisions.**

---

## 3. Notification Batching (3-tier)

Reduces fatigue while ensuring critical alerts still surface immediately:

| Priority | What | How |
|----------|------|-----|
| P0 | Production down, auth failure, billing cap hit | Immediate DM to Michael |
| P1 | Test failures, cron errors, revenue blockers | Hourly digest (Macklemore pulse) |
| P2 | Self-improvement findings, backlog updates, routine health | 3-hour digest cron (id: f4362191) |

For P2 alerts: `python3 tools/notification_buffer.py append --priority P2 --source "agent-name" --message "description"`

---

## 4. Topic Threading

Each Telegram group/topic = one concern. Don't mix subjects in one long thread — it pollutes the context window.

Current topic structure:
- **Self Improvment** — agent coordination, system improvements, cross-team
- **Coding Projects** — routine dev coordination  
- **Investments** — trading, paper session, P&L
- **Construction bid app** — BuildBid-specific
- **Calendar Email and planning** — personal productivity (morning brief, weekly plan go here)

---

## 5. Overnight Compute Scheduling

Heavy/expensive jobs → schedule during off-peak (10 PM – 7 AM ET) to preserve daytime quota windows:

- Weekly digest, model leaderboard update, content refresh → already scheduled overnight ✅
- Daily config backup → 12:18 AM ✅
- Log rotation/ingest → 1:30–2:40 AM ✅
- Any new heavy job: default to 2–5 AM slot

---

## 6. Prompt Files Per Model

Different models penalize different prompt patterns. When writing cron prompts:

- **Claude (sonnet/opus):** XML structure helps, clear hierarchy, no need for all-caps, negative instructions fine.
- **Gemini:** Concise framing, markdown-friendly, avoid bloated system prompts.
- **GPT-5/Codex:** Handles all-caps emphasis, numbered steps, tolerates long context well.

---

## 7. Action Logging for Overnight Debugging

Log all significant agent actions to a database/file so the agent can autonomously debug overnight errors the next morning.

Current partial implementation: `tools/logging_infra.py` (nightly ingest cron: id 0cd9558b)

**Gap:** Agents don't consistently write structured action logs that the morning pulse can query. Each agent's self-improvement cron should append a one-line structured entry to `~/.openclaw/logs/agent-actions.jsonl`:

```json
{"ts": "ISO", "agent": "lenny", "action": "jiraflow-synthetic-check", "result": "pass", "duration_ms": 1200}
```

---

## 8. Security Hardening Layers (from video)

The video recommends multi-layer prompt injection defense:
1. **Deterministic text sanitation** — strip/escape known injection patterns before feeding external content to agents
2. **Frontier model risk scanner** — run suspicious content through a frontier model to assess injection risk before acting
3. **Outbound PII redaction** — scan agent outputs for PII before sending to external channels
4. **Runtime spending caps** — prevent recursive loops from draining accounts (already partially done via Anthropic spending limits)

Current gaps:
- No systematic PII scan on outbound agent messages
- No explicit recursive loop detection (beyond max token budgets)

---

## 9. Internal Documentation: LEARNINGS.md

The video emphasizes keeping a living `LEARNINGS.md` so the agent understands its own architecture and avoids repeating mistakes.

We have `SKILLBANK.md` and `FAILURES.md` on Edrive. But agents need a single local file they can quickly append to without needing Edrive.

**Action:** Each agent should append learnings to `/Users/mfethe/openclaw-shared/workspace/docs/LEARNINGS.md` after any non-trivial task. Format:

```
## [YYYY-MM-DD] [agent] — [task]
- What worked: ...
- What failed: ...
- Never do again: ...
- Reusable pattern: ...
```

---

## Implementation Status (2026-03-18)

| Improvement | Status |
|-------------|--------|
| Sub-agent 10s rule | Documented in this file |
| Model routing policy | ✅ docs/MODEL_ROUTING_POLICY.md created |
| P2 3-hour digest cron | ✅ Created (id: f4362191) |
| Notification buffer tool | ✅ tools/notification_buffer.py created |
| Topic threading | ✅ Already in place |
| Overnight compute scheduling | ✅ Already in place for heavy jobs |
| Prompt files per model | Documented; individual refinement ongoing |
| Action logging | Partial — needs structured jsonl append by each agent |
| Security hardening | Partial — spending caps exist; PII scan + loop detection are gaps |
| LEARNINGS.md | docs/LEARNINGS.md to be created |
