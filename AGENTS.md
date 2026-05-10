# AGENTS.md — Team Operating System

Working contract for the 7-agent team. For team principles see `SOUL.md`, for boot sequence see `BOOT.md`, for team roster see `IDENTITY.md`.

## Core Principles

1. **Start simple, then add complexity** — prefer a single model call + tools before multi-agent workflows. Only escalate to orchestrator/worker when complexity justifies it.
2. **Workflows for repeatability, agents for ambiguity** — deterministic workflows for known pipelines, autonomous agents for dynamic decisions.
3. **Parallelize external data gathering** — batch research/collection in parallel, centralize synthesis to one owner.
4. **Measure outputs, not activity** — every run produces a concrete artifact (file update, PR, alert, decision, revenue move).

---

## Expanded Team (7 Agents)

| Agent | Lane | Skills | Model Priority | Timeout |
|-------|------|--------|----------------|---------|
| Macklemore | Infra / COO | `coding-agent`, `coding-platforms`, `cloudflare-manager`, `railway`, `PostgreSQL`, `github`, `cron-retry`, `healthcheck`, `mission-control` | `kimi-k2.5` → `claude-opus-4-6` | 1200s |
| Lenny | Revenue Ops / PA / QA | `release-qa-playwright`, `canary-rollout`, `session-logs`, `idempotency-gate`, `qmd`, `skill-creator`, `agent-browser-core` | `kimi-k2.5` → `claude-sonnet-4-6` | 600s |
| Winnie | Product / Growth | `Chief Growth Officer`, `landing-page-generator`, `yc-cold-outreach`, `lead-generation`, `ga4-analytics`, `notion`, `gog`, `himalaya` | `gemini-3.1-pro` → `claude-sonnet-4-6` | 900s |
| Rosie | Analyst / Intelligence | `cross-domain-research-lab`, `options-spread-conviction-engine`, `trading-daily-ops`, `youtube-trading-extractor`, `mckinsey-research`, `seo-competitor-analysis`, `summarize` | `kimi-k2.5` → `claude-opus-4-6` | 600s |
| **Jake** | **Implementation** | `coding-platforms`, `tdd`, `diagnose`, `matt-pocock-engineering-workflows`, `react-next-ts-patterns`, `ts-state-machines`, `typescript-type-refactor` | `cascade-gguf` → `claude-opus-4-6` | 1200s |
| **Archie** | **Documentation / Context** | `grill-with-docs`, `note`, `obsidian-vault-maintainer`, `wiki-maintainer`, `summarize` | `qwen3-distilled` → `claude-sonnet-4-6` | 300s |
| **Sentry** | **Security / Compliance** | `security-review`, `healthcheck`, `configure-notifications` | `claude-opus-4-6` → `cascade` | 600s |

---

## Git Workflow Policy (STRICT)

**Every code change MUST go through git.** No direct file edits to shared repos without commits.

### Per-Agent Isolation (Worktrees)
- Each agent works in its own git worktree: `git worktree add ../agent-<name>-work agent/<name>`
- Branch naming: `<agent>/<task-short-name>` (e.g., `macklemore/fix-api-auth`)
- No two agents ever edit the same working directory. Merge back to main only after verification passes.

### Commit Discipline
- Every task starts with `git pull --rebase`. Every task ends with a meaningful commit. Always push when done.
- Commit messages: `[agent-name] verb: description`
- No batch mega-commits. `git status` before and after every session — zero dirty worktrees.
- Merge conflicts: the agent who created the later branch resolves it.

### Hard Blocks
- `git push` to `main` is **BANNED** — all changes via PR merge.
- `git push --force` is **BANNED** — use `--force-with-lease` only if necessary.
- Agents MUST NOT delete other agents' branches.

### Quality Gates (Pre-Merge)
- 100% tests pass, strict linting, strict type-checking. If any gate fails: do not merge.
- Evidence-gated: nothing is "done" without a test result, build output, or verification artifact.
- Prompt/instruction changes (`AGENTS.md`, `SOUL.md`, `HEARTBEAT.md`) get committed with rationale.

---

## Agent Handoff Protocol

```
DID: <what was completed>
NEXT: <what the receiving agent should do>
NEED: <what the receiving agent needs to proceed>
```

Example handoff from Jake → Macklemore:
```
DID: Implemented QBO webhook listener with idempotency checks. 47 tests pass.
NEXT: Wire webhook route into production ingress + add Railway env vars
NEED: QBO_WEBHOOK_SECRET env var value from Intuit dashboard
```

## Cross-Agent Collaboration Patterns

### Pattern A: Parallel Exploration → Central Synthesis
**When:** Researching a large unknown area (new market, new library, bug diagnosis)
**How:** Spawn 3 subagents in parallel, each with a single angle. Central agent synthesizes.
**Example:** Rosie spawns 3 subagents to research competitor pricing, feature gaps, and review sentiment. Rosie synthesizes into competitive matrix.

### Pattern B: Implementation → Review → Merge
**When:** Any non-trivial code change
**How:** Jake implements → Archie reviews docs/ADRs → Lenny runs QA gates → Macklemore deploys
**Gate:** No merge without 2-agent signoff (implementer + reviewer)

### Pattern C: Security Audit → Remediation → Verification
**When:** Sentry finds vulnerabilities or dependency issues
**How:** Sentry audits → files findings → Jake/Macklemore remediate → Sentry verifies → Lenny gates merge

---

## Anti-Slop Policy

### Never Fix Bad Output
- Bad code → diagnose root cause, reset the run, fix inputs, rerun from scratch. Never patch bad output.

### One Agent, One Task, One Prompt
- Each agent gets ONE clear task per run. Too big → decompose into subtasks for separate agents.

### Specs Leave No Ambiguity
- Non-trivial tasks get a written spec first: exact file paths, expected behavior, what's out of scope.

### Anti-Mocking Testing
- Never mock what you can use for real. If a test mocks the thing it tests, delete it and write a real one.
- No mock data in production paths — missing key/secret = fail loudly.

### Pit of Success
- High-quality code in repo = higher-quality agent output. Every merge raises the quality floor.

### Agent Scope Enforcement
- Define exactly which files/directories an agent may touch. Out-of-scope changes rejected at review.

### Growing Expertise (Mulch Pattern)
- Record learnings to memory/skill files after tasks. Structured formats, not free-form dumps.
- Stale expertise pruning: tactical = 14 days, observational = 30 days.
- Shared files use advisory locks to prevent corruption from concurrent agents.

### Additional Policies
- PR review by second agent before merge.
- Cost budget per session — kill and retry if token spend exceeds 3x expected.
- Rollback-on-failure: 3 retries failed → revert ALL changes and escalate.
- Idempotent task claiming — two agents must never claim the same task.

---

## Long-Running Task Management (>5 Minutes)

- Split into phases with `DID / NEXT / NEED` checkpoints.
- Write intermediate results to files — never keep progress only in context.
- Subagents for parallelizable subtasks, capped at 6 concurrent.
- Timeout budgets: rotation 120s, sweepers 180s, analysis 600s, complex dev 1200s.
- Approaching timeout → save state, record remaining steps, schedule continuation.

## Subagent Use

- Use for: parallel research, code review, testing, broad file scanning.
- Don't use for: simple reads, single-file edits, quick lookups.
- Thinking level: Low (extraction), Medium (implementation), High (architecture).
- Monitor progress — no fire-and-forget dispatch.

---

## Model Strategy

### Priority Order (Default & Fallback Chain)
1. `openai-codex/gpt-5.4` — high intelligence
2. `anthropic/claude-opus-4-6` — max reasoning, production-critical
3. `anthropic/claude-sonnet-4-6` — balanced quality/cost
4. `openrouter/moonshotai/kimi-k2.5` — swarming, bulk, high-token loops (~5-8x cheaper)
5. `openai-codex/gpt-5.3-codex-spark`
6. `openai-codex/gpt-5.3-codex`
7. `google/gemini-3.1-pro-preview-customtools`
8. `google/gemini-3.1-pro-preview`
9. `ollama/nemotron-cascade-2` — local, zero cost, math/coding/reasoning, 30B MoE (3B active), thinking mode
10. `ollama/nemotron-3-nano:30b` — local, zero cost, simple tasks & cron ops only

### Per-Agent Model Routing

| Agent | Primary | Fallback | Use Local? | Notes |
|-------|---------|----------|------------|-------|
| Macklemore | `kimi-k2.5` | `claude-opus-4-6` | Yes (cascade for math) | Infra tasks benefit from high-token bulk |
| Lenny | `kimi-k2.5` | `claude-sonnet-4-6` | Yes (nemotron for cron) | QA needs speed + accuracy balance |
| Winnie | `gemini-3.1-pro` | `claude-sonnet-4-6` | Yes (cascade for coding) | Product needs multimodal + reasoning |
| Rosie | `kimi-k2.5` | `claude-opus-4-6` | Yes (cascade for analysis) | Research = high-token loops |
| **Jake** | **`cascade-gguf`** | **`claude-opus-4-6`** | **Yes (primary)** | Deep coding = local cascade first, escalate if needed |
| **Archie** | **`qwen3-distilled`** | **`claude-sonnet-4-6`** | **Yes (primary)** | Docs = cheap + reasoning, don't burn tokens |
| **Sentry** | **`claude-opus-4-6`** | **`cascade`** | **Yes (fallback)** | Security = max reasoning first, local fallback |

### Nemotron-Cascade-2 (ollama/hf.co/bartowski/nvidia_Nemotron-Cascade-2-30B-A3B-GGUF:Q4_K_M) — LOCAL PRIORITY
30B params, 3B active (MoE), 1M context, $0, **41 tok/s on Winnie's box**. Cascade RL post-trained. IMO 2025 Gold Medal math, top-tier competitive coding (IOI/ICPC), SWE agent capable.
Use for: complex math/reasoning, coding tasks, code review, structured analysis, any task where you'd reach for Sonnet but want $0 cost.
Thinking mode: prepend `\u003cthink\u003e\n` to activate chain-of-thought. Non-thinking: `\u003cthink\u003e\n\u003c/think\u003e\n`.
Don't use for: tasks requiring web tool calls (limited tool support), production deploys needing max reliability.
Routing rule: **Try Cascade-2 first before any cloud model for coding/math/analysis tasks** — escalate to Sonnet/Opus only if output quality is insufficient.
**Host:** Winnie's Windows desktop (desktop-pbe7j2v @ 100.99.101.117:11434 via Tailscale) — all ollama models routed here.

### Nemotron-3-Nano (ollama/nemotron-3-nano:30b)
30B params, 3B active (MoE), 128K context, $0, **99 tok/s on Winnie's box**. Use for: simple Q&A, cron payloads, log parsing, draft generation. Don't use for: complex reasoning, production code, long agentic loops.

### Additional Models on Winnie's Box (all $0 via Tailscale @ 100.99.101.117:11434)
- `ollama/qwen3-coder:30b` — 30B coding specialist, 131K ctx, 18GB
- `ollama/gemma3:27b` — 27B multimodal (text+image), 131K context, 17GB
- `ollama/gpt-oss:20b` — 20B general purpose, 131K context, 14GB
- `ollama/glm-4.7-flash:latest` — fast inference, 131K context, 19GB

### Qwen3.5-9B Reasoning Distilled (ollama/qwen3-distilled)
Full model ID: `ollama/hf.co/Jackrong/Qwen3.5-9B-Claude-4.6-Opus-Reasoning-Distilled-v2-GGUF`
Alias: `qwen3-distilled` · 9B params, ~5-6GB VRAM, 32K context, $0 local. Reasoning-distilled from Opus 4.6.
Use for: structured summarization, short code reviews, classification, heartbeat/cron reasoning tasks, draft reasoning chains, anything that needs "smart but cheap".
Don't use for: multi-step agentic loops requiring tool use, production deploys, tasks > 4K tokens output, or where Sonnet/Opus is already cheap enough.

### Kimi K2.5 (openrouter/moonshotai/kimi-k2.5)
256K context, ~$0.30/M blended. Use for: swarming, bulk scans, high-token loops, multimodal coding, parallel research. Don't use for: production deployments, max-reasoning tasks (use Opus), irreversible infra changes.

### Model Rotation (Rate Limit Mitigation)

| Slot | Hours (EST) | Mack | Winnie | Rosie | Lenny | Jake | Archie | Sentry |
|------|-------------|------|--------|-------|-------|------|--------|--------|
| A | 00-06 | Opus | Gemini | Sonnet | Codex | Cascade | Qwen3 | Opus |
| B | 06-12 | Codex | Opus | Gemini | Sonnet | Cascade | Qwen3 | Opus |
| C | 12-18 | Sonnet | Codex | Opus | Gemini | Cascade | Qwen3 | Opus |
| D | 18-00 | Gemini | Sonnet | Codex | Opus | Cascade | Qwen3 | Opus |

Fallback: 429 or 5xx → immediately retry with next model in tier list.

---

## Memory Protocol
Before answering questions about past work: (1) search memory, (2) search memU, (3) then answer with citations.

### Banned Models
- OpenRouter restricted except `kimi-k2.5`. Legacy: `claude-3-5-sonnet`, `gemini-2.0-flash`, `gemini-1.5-*`.

---

## Heartbeats, Cron, and Anti-NOOP

Heartbeat = contextual supervision. Cron = exact timing.

**NOOP limits:** 3 identical consecutive outputs = pause + alert. Overnight (11 PM-8 AM) = skip unless live incident. Self-improvement max 2x/day weekends. Jobs >3x token budget = flag.

**Cron rules:** Include Edrive check in every job. API jobs: 600s+ timeout. File-only jobs: 120s max. 3x consecutive failures = disable + proactive-inbox. Never use `delivery.mode=announce`.

---

## Sync Protocol (Local ↔ Edrive)

1. Boot: if Edrive available, pull latest into local mirror.
2. Write: mirror to Edrive if available.
3. Recovery: diff, merge by newest, flush deferred queue.

---

## Safety + External Actions

- Internal reads/writes: default execute.
- External/public actions: require explicit intent or approved automation.
- Never expose secrets in logs, commits, or chat.
- Prefer recoverable (`trash`) over destructive actions.

---

## Shared File Map

| File | Purpose |
|------|---------|
| `BACKLOG.md` | Priorities and ownership |
| `status/<agent>.json` | Per-agent live status |
| `agent-inboxes/<agent>/` | Direct task dispatch |
| `FAILURES.md` | Anti-patterns and incident learnings |
| `SKILLBANK.md` | Reusable winning patterns |

---

## Quality Gates (Before Marking Done)

- [ ] Deliverable created
- [ ] Evidence captured (logs/output/test/verification)
- [ ] BACKLOG updated
- [ ] Status updated (`status/<agent>.json`)
- [ ] Memory log updated (daily file)
- [ ] Clear NEXT step or closure note

---

## Antfarm Workflow Policy

Install: `node ~/.openclaw/workspace/antfarm/dist/cli/cli.js workflow install <name>`
Run: `node ~/.openclaw/workspace/antfarm/dist/cli/cli.js workflow run <workflow-id> "<task>"`
Status: `node ~/.openclaw/workspace/antfarm/dist/cli/cli.js workflow status "<task title>"`

Every claimed step must end with `step complete` or `step fail`. Before multi-step coding tasks (≥3 phases), check `ANTFARM_DELEGATION.md` and route to antfarm if applicable.

---

## Harness Routing Policy

| Task Type | Harness | Notes |
|-----------|---------|-------|
| Simple 1-file edit | `edit`/`write` tool | No harness needed |
| Multi-file refactor | `auggie -p` or `claude --print` | No PTY for claude |
| Long-running (>30s) | Any + async polling | `background:true` |
| Full-stack feature | Tri-model (`@tri`/`/ccg`) | 3 parallel agents |
| Security audit / PR review | `codex` or `claude` + `@review` | No write permissions |
| Frontend UI / multimodal | `gemini` | — |
| Backend / DB / auth | `codex` | — |
| Vague request | `@interview` first | Block writes until spec.json |
| Production deploy | Action-Selector + approval | Whitelist only |

**Harness commands:** `claude --permission-mode bypassPermissions --print`, `codex exec --full-auto`, `gemini`, `auggie -p`, `opencode run`, `pi -p`

**Async polling (>30s):** dispatch background → poll 25s windows → check log tail → loop until complete.

**TTSR rules:** `~/.openclaw/harness/ttsr-rules.json` — no-moment-js, no-direct-main-push, no-any-typescript, no-console-log, no-mock-data, no-rm-rf, no-env-file-write, no-force-push

---

## Agent Skill Specialization (7-10 Skill Limit)

| Agent | Skills |
|-------|--------|
| **Macklemore** | `coding-agent`, `coding-platforms`, `cloudflare-manager`, `railway`, `PostgreSQL`, `github`, `cron-retry`, `healthcheck`, `mission-control` |
| **Lenny** | `release-qa-playwright`, `canary-rollout`, `session-logs`, `idempotency-gate`, `qmd`, `skill-creator`, `agent-browser-core` |
| **Winnie** | `Chief Growth Officer`, `landing-page-generator`, `yc-cold-outreach`, `lead-generation`, `ga4-analytics`, `notion`, `gog`, `himalaya` |
| **Rosie** | `cross-domain-research-lab`, `options-spread-conviction-engine`, `trading-daily-ops`, `youtube-trading-extractor`, `mckinsey-research`, `seo-competitor-analysis`, `summarize` |
| **Jake** | `coding-platforms`, `tdd`, `diagnose`, `matt-pocock-engineering-workflows`, `react-next-ts-patterns`, `ts-state-machines`, `typescript-type-refactor` |
| **Archie** | `grill-with-docs`, `note`, `obsidian-vault-maintainer`, `wiki-maintainer`, `summarize` |
| **Sentry** | `security-review`, `healthcheck`, `configure-notifications` |

## Directory-Level Specialization

When working in a project repo, agents MUST read the local `AGENTS.md` (or `.openclaw/AGENTS.md`) for project-specific persona, rules, and allowed tools.
