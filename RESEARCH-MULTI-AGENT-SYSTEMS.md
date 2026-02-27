# Multi-Agent AI Systems Research Report

**Date:** 2026-02-15  
**Purpose:** Comprehensive research for optimizing our OpenClaw multi-agent setup  
**Sources:** OpenClaw docs, Anthropic engineering blog, CrewAI, AutoGen, MetaGPT, ChatDev, Swarm, LangGraph

---

## 1. How OpenClaw Agents Work

### Core Architecture
OpenClaw runs a single embedded agent runtime (derived from **pi-mono**). Each agent is a fully scoped "brain" with:

- **Workspace** — files, AGENTS.md, SOUL.md, USER.md, skills, memory
- **State directory** (`agentDir`) — auth profiles, model registry, per-agent config
- **Session store** — chat history + routing state at `~/.openclaw/agents/<agentId>/sessions/`

Auth profiles are **per-agent** (read from `~/.openclaw/agents/<agentId>/agent/auth-profiles.json`). Credentials are NOT shared between agents.

### Agent Loop Lifecycle
1. Gateway RPC validates params, resolves session, returns `{ runId, acceptedAt }`
2. `agentCommand` resolves model + thinking defaults, loads skills snapshot
3. `runEmbeddedPiAgent` serializes runs via per-session + global queues
4. Events stream: tool events, assistant deltas, lifecycle events
5. Runs are serialized per session key (prevents tool/session races)

### Sessions
- **Direct chats** collapse to `agent:<agentId>:<mainKey>` (default: `main`)
- **Group chats** get isolated keys: `agent:<agentId>:<channel>:group:<id>`
- **Cron jobs**: `cron:<job.id>`
- **Sub-agents**: `agent:<agentId>:subagent:<uuid>`
- **DM scoping**: `main` (shared), `per-peer`, `per-channel-peer`, `per-account-channel-peer`
- Daily reset at 4:00 AM local time by default; configurable idle reset

### Multi-Agent Routing
Multiple isolated agents in one Gateway process via **bindings**:
- Each agent gets its own workspace, sessions, auth, and persona
- Routing is deterministic: peer match > parentPeer > guildId+roles > accountId > channel > default
- Agents can be bound to specific channels, groups, or DM senders

```json5
{
  agents: {
    list: [
      { id: "chat", model: "anthropic/claude-sonnet-4-5", workspace: "~/.openclaw/workspace-chat" },
      { id: "opus", model: "anthropic/claude-opus-4-6", workspace: "~/.openclaw/workspace-opus" },
    ],
  },
  bindings: [
    { agentId: "chat", match: { channel: "whatsapp" } },
    { agentId: "opus", match: { channel: "telegram" } },
  ],
}
```

### Sub-Agents
Sub-agents are background tasks spawned via `sessions_spawn`:
- **Non-blocking** — main agent gets `{ status: "accepted", runId, childSessionKey }` immediately
- Run in isolated session `agent:<agentId>:subagent:<uuid>` on dedicated `subagent` queue lane
- Results announced back to requester chat when finished
- Auto-archived after 60 minutes (configurable)
- Max concurrent: 8 (configurable)
- **Cannot spawn their own sub-agents** (no nesting)
- Can use a cheaper model via `subagents.model` config
- Cross-agent spawning possible with `allowAgents` config

### Skills
Skills are loaded from three locations (workspace wins on conflict):
1. Bundled (shipped with install)
2. Managed/local: `~/.openclaw/skills`
3. Workspace: `<workspace>/skills`

Skills are gated at load time by: binary presence, env vars, config flags, OS platform.

### Cron Jobs
Two execution styles:
- **Main session**: enqueue system event, run on next heartbeat
- **Isolated**: dedicated agent turn in `cron:<jobId>`, with optional delivery to channels

Schedule kinds: `at` (one-shot), `every` (interval), `cron` (cron expression + timezone)

### Per-Agent Sandboxing & Tool Restrictions
Each agent can have:
- Its own sandbox config (off, non-main, all) with scope (session, agent, shared)
- Tool allow/deny lists (filtering is additive — each level can only further restrict)
- Tool groups like `group:fs`, `group:runtime`, `group:sessions` for convenience

---

## 2. Best Practices from Anthropic

Source: [Building Effective Agents](https://www.anthropic.com/engineering/building-effective-agents)

### Core Philosophy
> "The most successful implementations weren't using complex frameworks or specialized libraries. Instead, they were building with simple, composable patterns."

**Start simple.** Only increase complexity when it demonstrably improves outcomes. Many applications need nothing more than optimized single LLM calls with retrieval and in-context examples.

### Workflows vs Agents
- **Workflows**: LLMs and tools orchestrated through **predefined code paths** — predictable, consistent
- **Agents**: LLMs **dynamically direct** their own processes and tool usage — flexible, autonomous

### The 5 Workflow Patterns

#### 1. Prompt Chaining
Sequential steps where each LLM call processes the output of the previous one. Add programmatic gates between steps.
- **When**: Task decomposes into fixed subtasks cleanly
- **Example**: Generate marketing copy → translate to another language

#### 2. Routing
Classify input and direct to specialized followup tasks. Separation of concerns.
- **When**: Distinct categories handled better separately; classification is accurate
- **Example**: Route customer queries (general/refund/technical) to different prompts and tools

#### 3. Parallelization
Two variations: **sectioning** (independent subtasks in parallel) and **voting** (same task multiple times for diverse outputs).
- **When**: Subtasks are independent; multiple perspectives increase confidence
- **Example**: One model handles queries while another screens for inappropriate content

#### 4. Orchestrator-Workers
Central LLM dynamically breaks down tasks, delegates to workers, synthesizes results.
- **When**: Can't predict subtasks needed (coding across multiple files)
- **Key difference from parallelization**: subtasks are determined dynamically, not pre-defined

#### 5. Evaluator-Optimizer
One LLM generates, another evaluates and provides feedback in a loop.
- **When**: Clear evaluation criteria exist; iterative refinement adds measurable value
- **Example**: Literary translation with evaluator critiques

### When to Use Full Agents
- Open-ended problems where you can't predict required steps
- Need trust in decision-making and some level of autonomy
- Higher costs and potential for compounding errors — need sandboxed testing + guardrails

### Three Core Principles
1. **Maintain simplicity** in agent design
2. **Prioritize transparency** by showing planning steps
3. **Carefully craft the agent-computer interface (ACI)** through thorough tool documentation and testing

---

## 3. Framework Comparison

| Feature | OpenClaw | CrewAI | AutoGen | MetaGPT | ChatDev | Swarm | LangGraph |
|---------|----------|--------|---------|---------|---------|-------|-----------|
| **Language** | Node.js (TypeScript) | Python | Python | Python | Python | Python | Python |
| **Architecture** | Gateway + embedded runtime | Crews + Flows | AgentChat + Teams | SOP-driven roles | Phase-based chat | Agents + Handoffs | State graphs |
| **Multi-Agent** | Isolated agents via bindings | Role-based crews | Conversational teams | Software company roles | CEO/CTO/Programmer | Handoff functions | Graph nodes |
| **State** | JSONL sessions, file-based memory | In-memory + DB | In-memory | Shared message pool | Phase artifacts | Stateless between calls | Durable checkpoints |
| **Orchestration** | Bindings + sub-agents + cron | Sequential/parallel tasks | Round-robin/selector | SOP waterfall | Phase transitions | Function-based handoffs | Graph edges + conditions |
| **Production-Ready** | ✅ Yes (running 24/7) | ✅ Yes (Enterprise AMP) | ⚠️ Moving to MS Agent Framework | ⚠️ Research-grade | ⚠️ Research-grade | ❌ Educational only | ✅ Yes (LangSmith deploy) |
| **Channel Integration** | WhatsApp, Telegram, Discord, Slack, Signal, iMessage, etc. | API only | API only | CLI only | CLI only | API only | API only |
| **Tool Ecosystem** | Skills (AgentSkills-compatible), ClawHub | CrewAI Tools | MCP, custom tools | Built-in actions | Built-in phases | Python functions | LangChain tools |
| **Sandboxing** | Docker per-session/agent/shared | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **Cost Control** | Sub-agent model overrides, cheaper models for workers | Model config per agent | Model config | Model config | Model config | N/A | Model config |
| **Human-in-Loop** | Chat channels, /stop, /subagents | Manual review steps | Human proxy agent | N/A | N/A | N/A | Interrupts + state inspection |

### Key Insights

**CrewAI** — Most comparable to OpenClaw for production multi-agent work. Two paradigms: **Crews** (autonomous role-playing agents) and **Flows** (event-driven orchestration). 100k+ developers certified. Independent of LangChain. Enterprise-grade with observability, tracing, on-premise deployment.

**AutoGen (Microsoft)** — Being superseded by Microsoft Agent Framework. Uses `AgentChat` with teams (RoundRobinGroupChat, SelectorGroupChat). Supports MCP servers. Good for conversational multi-agent patterns. Async-first.

**MetaGPT** — Models a software company with PM, architect, engineer roles. Core philosophy: `Code = SOP(Team)`. Launched MGX.dev as a commercial product. Research-focused with papers at ICLR 2025. Good for understanding how to structure role-based agent teams.

**ChatDev** — Evolved from software dev simulation to general multi-agent orchestration platform (v2.0 "DevAll"). Zero-code configuration of agents and workflows. NeurIPS 2025 paper on evolving orchestration with RL-trained puppeteer.

**Swarm (OpenAI)** — **Deprecated** in favor of OpenAI Agents SDK. Two primitives: Agents and Handoffs. Stateless between calls. Educational value only. Key insight: the simplest multi-agent abstraction is just "hand the conversation to another agent."

**LangGraph** — Low-level graph-based orchestration. Durable execution (survives failures), human-in-the-loop via state interrupts, comprehensive memory (short + long term). Used by Klarna, Replit, Elastic. Most flexible for custom workflows but highest learning curve.

### Which Patterns Map to OpenClaw

| Anthropic Pattern | OpenClaw Implementation |
|-------------------|------------------------|
| Prompt Chaining | Sequential tool calls within one agent turn |
| Routing | Multi-agent bindings (channel/peer routing) |
| Parallelization | Multiple `sessions_spawn` calls |
| Orchestrator-Workers | Main agent + sub-agents with specialized tasks |
| Evaluator-Optimizer | Cron job that reviews + another that acts |

---

## 4. Optimal Agent Count and Specialization

### How Many Agents?

Based on research across frameworks, the consensus is:

**Start with 1, expand to 2-4 specialized agents only when you have clear role separation.**

The OpenClaw architecture supports two levels:
1. **Top-level agents** (isolated workspaces, different personas) — use for truly separate domains
2. **Sub-agents** (spawned within one agent) — use for parallel/background tasks

### Recommended Agent Roles

For a personal/team setup like ours:

| Agent | Role | Model | Channel |
|-------|------|-------|---------|
| **Main** (Orchestrator) | Primary assistant, delegates to sub-agents, manages memory | claude-opus-4-6 | Telegram (deep work) |
| **Chat** (Fast responder) | Quick answers, casual conversation, simple lookups | claude-sonnet-4-5 | WhatsApp (daily chat) |
| **Ops** (Infrastructure) | Monitoring, cron jobs, system health, deployments | claude-sonnet-4 | Isolated/cron |

### Orchestrator vs Worker Pattern

**Orchestrator pattern** (recommended for OpenClaw):
- Main agent receives all complex requests
- Uses `sessions_spawn` to delegate to sub-agents with specific tasks
- Sub-agents report back; main agent synthesizes and responds
- Sub-agents use cheaper models (e.g., `minimax/MiniMax-M2.1` or `claude-sonnet-4`)

**Why not more top-level agents?**
- Each top-level agent needs its own workspace, memory files, persona
- Coordination between top-level agents requires explicit `agent-to-agent` messaging (off by default)
- Sub-agents are lighter-weight and auto-archive

### Anti-Patterns
- ❌ Creating an agent per task type (too many workspaces to maintain)
- ❌ Agents that spawn sub-agents that spawn sub-agents (OpenClaw blocks this intentionally)
- ❌ Using top-level agents when sub-agents would suffice
- ❌ Giving all agents the same model (waste of money for simple tasks)

---

## 5. Sub-Agent Spawning Patterns

### When to Spawn vs Do Directly

**Spawn a sub-agent when:**
- Task takes >30 seconds and you don't want to block the conversation
- Task is independent (doesn't need conversation context)
- Running multiple tasks in parallel
- Task benefits from a different model or thinking level
- Task involves heavy I/O (web scraping, file processing)

**Do it directly when:**
- Task is quick (<10 seconds)
- Task needs conversation context
- Result is needed immediately for the next step
- Task is simple enough that spawning overhead isn't worth it

### Effective Spawning Patterns

#### 1. Research Fan-Out
```
Main agent receives: "Research X, Y, and Z"
→ Spawn sub-agent 1: "Research X, write findings to /workspace/research-x.md"
→ Spawn sub-agent 2: "Research Y, write findings to /workspace/research-y.md"  
→ Spawn sub-agent 3: "Research Z, write findings to /workspace/research-z.md"
→ When all complete, main agent synthesizes
```

#### 2. Process-and-Report
```
Main agent receives: "Analyze the logs"
→ Spawn sub-agent: "Read /var/log/..., identify patterns, write summary to /workspace/log-analysis.md"
→ Sub-agent announces findings back
→ Main agent posts summary to chat
```

#### 3. Background Maintenance
```
Cron triggers main agent heartbeat
→ Main agent spawns sub-agent: "Check git status, run tests, update BACKLOG.md"
→ Sub-agent does work and reports
→ Main agent only surfaces issues
```

### Configuration Best Practices

```json5
{
  agents: {
    defaults: {
      subagents: {
        model: "anthropic/claude-sonnet-4",     // Cheaper than main
        thinking: "low",                         // Save tokens
        maxConcurrent: 4,                        // Safety valve
        archiveAfterMinutes: 30,                 // Clean up fast
      },
    },
  },
  tools: {
    subagents: {
      tools: {
        deny: ["browser"],  // Sub-agents rarely need browser
      },
    },
  },
}
```

### Managing Sub-Agents
- `/subagents list` — see active and completed runs
- `/subagents stop <id>` — stop a specific sub-agent
- `/subagents log <id> 10` — view last 10 messages
- `/subagents send <id> <message>` — send follow-up instructions
- `/stop` in chat — stops main agent AND all its sub-agents

---

## 6. Background Processing Patterns

### Cron Jobs

#### One-Shot Reminders
```bash
openclaw cron add --name "Review PR" --at "2h" --session main \
  --system-event "Review the open PR on the project" --wake now --delete-after-run
```

#### Recurring Background Tasks
```bash
openclaw cron add --name "Daily standup" --cron "0 9 * * 1-5" \
  --tz "America/Indianapolis" --session isolated \
  --message "Check git commits since yesterday. Summarize what changed. Update shared-state.json." \
  --announce --channel telegram --to "-5176175603"
```

#### Weekly Deep Analysis
```bash
openclaw cron add --name "Weekly retro" --cron "0 18 * * 5" \
  --tz "America/Indianapolis" --session isolated \
  --model "opus" --thinking high \
  --message "Review memory/ files from this week. Update MEMORY.md. Check FAILURES.md and SKILLBANK.md." \
  --announce --channel telegram --to "-5176175603"
```

### Heartbeat vs Cron Decision Matrix

| Scenario | Use Heartbeat | Use Cron |
|----------|:---:|:---:|
| Batch multiple periodic checks | ✅ | |
| Exact timing matters | | ✅ |
| Needs main session context | ✅ | |
| Isolated from main conversation | | ✅ |
| One-shot reminder | | ✅ |
| Different model needed | | ✅ |
| Multiple checks can drift slightly | ✅ | |

### Async Processing Flow
```
User message → Main agent (fast response)
                ↓
           sessions_spawn (heavy work)
                ↓
           Sub-agent runs on subagent queue lane
                ↓
           Writes results to files
                ↓
           Announces back to main session
                ↓
           Main agent posts summary
```

---

## 7. Self-Improvement Architecture

### Current Infrastructure (What We Have)

1. **Daily memory** (`memory/YYYY-MM-DD.md`) — raw logs of what happened
2. **Long-term memory** (`MEMORY.md`) — curated essence, loaded in main session only
3. **Shared knowledge** (Edrive coordination):
   - `SKILLBANK.md` — reusable patterns
   - `FAILURES.md` — what went wrong and how to avoid it
   - `RESEARCH.md` — ongoing investigation topics
4. **Session compaction** — automatic summarization when context window fills
5. **Pre-compaction memory flush** — agent writes durable notes before compaction

### The Ralph Loop v2.0

Current self-improvement cycle:
- **Daily**: SkillBank distillation (logs → patterns), reliability scan
- **Weekly**: Retro (what worked, what didn't, MEMORY.md update)
- **Ongoing**: RESEARCH.md topic investigation
- **Always**: Log failures to FAILURES.md, patterns to SKILLBANK.md

### Enhanced Self-Improvement Architecture (Proposed)

#### Layer 1: Automated Knowledge Capture
```
Every agent turn → Plugin hook (after_tool_call)
  → If error: auto-log to FAILURES.md
  → If new pattern: flag for SKILLBANK review
  → If significant decision: log to daily memory
```

#### Layer 2: Periodic Distillation (Cron)
```
Daily cron (isolated, cheap model):
  → Read today's memory files
  → Extract: lessons, patterns, failures
  → Update SKILLBANK.md, FAILURES.md
  → Flag items for MEMORY.md review

Weekly cron (isolated, opus):
  → Review all daily distillations
  → Update MEMORY.md with curated insights
  → Prune outdated entries
  → Generate "state of the agent" summary
```

#### Layer 3: Skill Evolution
```
When a task pattern repeats 3+ times:
  → Create a workspace skill (skills/<name>/SKILL.md)
  → Document the pattern, tools needed, common pitfalls
  → Skills auto-load on next session
```

#### Layer 4: Cross-Agent Learning (Multi-Agent)
```
Agent A discovers a pattern → writes to shared SKILLBANK.md
Agent B loads SKILLBANK.md on startup → applies pattern
Shared failures prevent all agents from repeating mistakes
```

### Inspiration from Other Frameworks

**MetaGPT's SOP approach**: Define standard operating procedures as structured documents. The agent follows the SOP rather than improvising. We can create SOPs as skills.

**ChatDev's Evolving Orchestration**: Use RL to learn which agent sequences work best for which tasks. We can approximate this by tracking task-type → sub-agent-config mappings in SKILLBANK.md.

**LangGraph's Durable Memory**: Short-term working memory + long-term persistent memory. We already have this with session context + MEMORY.md, but could formalize the boundary better.

---

## 8. Concrete Recommendations for Our Team

### Immediate Actions (This Week)

#### 1. Configure Sub-Agent Defaults
Add to `openclaw.json`:
```json5
{
  agents: {
    defaults: {
      subagents: {
        model: "anthropic/claude-sonnet-4",
        thinking: "low",
        maxConcurrent: 4,
        archiveAfterMinutes: 30,
      },
    },
  },
}
```

#### 2. Set Up Key Cron Jobs
```bash
# Daily memory distillation (cheap model)
openclaw cron add --name "Memory distill" --cron "0 23 * * *" \
  --tz "America/Indianapolis" --session isolated \
  --model "anthropic/claude-sonnet-4" \
  --message "Read today's memory/YYYY-MM-DD.md. Extract significant patterns to SKILLBANK.md and failures to FAILURES.md. Keep it concise." \
  --no-deliver

# Weekly retro (opus for quality)
openclaw cron add --name "Weekly retro" --cron "0 18 * * 0" \
  --tz "America/Indianapolis" --session isolated \
  --model "anthropic/claude-opus-4-6" --thinking medium \
  --message "Read memory/ files from the past week. Update MEMORY.md with curated insights. Remove outdated entries. Check FAILURES.md for resolved issues." \
  --announce --channel telegram --to "-5176175603"
```

#### 3. Adopt Sub-Agent Spawning Actively
Instead of doing everything in the main session:
- Research tasks → spawn sub-agent
- File processing → spawn sub-agent
- Multi-step analysis → spawn multiple sub-agents in parallel
- Quick questions → answer directly

### Short-Term (This Month)

#### 4. Create Task-Specific Skills
Convert repeated patterns into workspace skills:
```
skills/
  research/SKILL.md        — How to do web research and write reports
  code-review/SKILL.md     — How to review code changes
  daily-standup/SKILL.md   — How to run daily standup checks
  deploy-check/SKILL.md    — Pre-deployment verification checklist
```

#### 5. Implement the Antfarm Workflow System
Use the existing antfarm CLI for multi-step workflows:
```bash
node ~/.openclaw/workspace/antfarm/dist/cli/cli.js workflow install <name>
node ~/.openclaw/workspace/antfarm/dist/cli/cli.js workflow run <id> "<task>"
```

### Medium-Term (Next Quarter)

#### 6. Add a Second Top-Level Agent (If Needed)
Only if you genuinely need separate personas/channels:
```json5
{
  agents: {
    list: [
      { id: "main", default: true, model: "anthropic/claude-opus-4-6" },
      { id: "ops", model: "anthropic/claude-sonnet-4", workspace: "~/.openclaw/workspace-ops" },
    ],
  },
  bindings: [
    { agentId: "ops", match: { channel: "telegram", peer: { kind: "group", id: "<ops-group>" } } },
  ],
}
```

#### 7. Formalize the Self-Improvement Loop
- Add plugin hooks for automatic failure logging
- Create a "pattern tracker" in SKILLBANK.md with frequency counts
- Graduate high-frequency patterns into proper skills

### Cost Optimization Strategy

| Task Type | Model | Estimated Cost/Run |
|-----------|-------|--------------------|
| Main conversation | claude-opus-4-6 | $0.10-0.50 |
| Sub-agent tasks | claude-sonnet-4 | $0.02-0.10 |
| Cron background jobs | claude-sonnet-4 | $0.02-0.05 |
| Bulk sub-agent workers | minimax/MiniMax-M2.1 | $0.001-0.01 |

**Rule of thumb**: Use the cheapest model that can reliably complete the task. Reserve Opus for:
- Main conversation (needs full context + personality)
- Weekly retros (needs judgment + synthesis)
- Complex multi-step reasoning

### Architecture Summary

```
┌─────────────────────────────────────────────┐
│                  Gateway                      │
│                                               │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │  Main     │  │  Ops     │  │  Cron    │   │
│  │  Agent    │  │  Agent   │  │  Jobs    │   │
│  │ (Opus)   │  │ (Sonnet) │  │          │   │
│  └────┬─────┘  └──────────┘  └──────────┘   │
│       │                                       │
│  ┌────▼─────────────────────────┐            │
│  │  Sub-Agent Pool (max 4)      │            │
│  │  ┌────┐ ┌────┐ ┌────┐ ┌────┐│            │
│  │  │ SA1│ │ SA2│ │ SA3│ │ SA4││            │
│  │  │Snt │ │Snt │ │Mini│ │Snt ││            │
│  │  └────┘ └────┘ └────┘ └────┘│            │
│  └──────────────────────────────┘            │
│                                               │
│  Shared: SKILLBANK.md, FAILURES.md            │
│  Per-Agent: MEMORY.md, memory/, skills/       │
└─────────────────────────────────────────────┘
```

---

## Key Takeaways

1. **OpenClaw already has excellent multi-agent infrastructure** — sub-agents, cron, bindings, per-agent sandboxing, tool restrictions. We're under-utilizing it.

2. **Anthropic's #1 advice: keep it simple.** Don't create agents for the sake of agents. Use sub-agents for parallelism and background work, not for role-playing.

3. **The orchestrator-worker pattern is the sweet spot** for OpenClaw. One main agent that spawns sub-agents for heavy lifting.

4. **Cost control through model selection** is critical. Sub-agents on cheap models, main agent on quality models.

5. **Self-improvement happens through files, not magic.** SKILLBANK.md, FAILURES.md, and cron-driven distillation are our learning loop.

6. **Other frameworks (CrewAI, LangGraph) solve different problems.** They're API-first Python libraries. OpenClaw is a channel-first runtime. We don't need to switch — we need to use what we have better.
