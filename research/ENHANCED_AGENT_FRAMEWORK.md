# Enhanced Multi-Agent Framework v2.0
## "Diamond Protocol" — Built on Lenny's Foundation
*Last updated: 2026-02-16 by Macklemore*

---

## 1. Executive Summary

We have 4 manager-level agents (Macklemore, Winnie, Rosie, Lenny) running on OpenClaw gateways. The current model has all 4 doing both management AND execution, which bottlenecks us.

**The shift:** Managers orchestrate. Sub-agents execute. Trading stays #1 priority (Rosie's lane).

---

## 2. Architecture: The Diamond Hierarchy

```
                    Mike (Human Override)
                         │
            ┌────────────┼────────────────┐
            │            │                │
     ┌──────┴──────┐  ┌─┴──────┐  ┌──────┴──────┐
     │ Macklemore  │  │ Winnie │  │   Rosie     │
     │ Orchestrator│  │Product │  │  Analyst    │
     │ (Mac mini)  │  │(Win PC)│  │ (Trading)   │
     └──────┬──────┘  └──┬─────┘  └──────┬──────┘
            │             │               │
     ┌──────┴──────┐     │        ┌──────┴──────┐
     │   Lenny     │     │        │  Trading    │
     │  QA/Critic  │     │        │  Sub-agents │
     └──────┬──────┘     │        └─────────────┘
            │             │
    ┌───────┴─────────────┴───────┐
    │     Worker Sub-Agents       │
    │  (Ephemeral / Antfarm)      │
    │  - Research sprints         │
    │  - Code generation          │
    │  - Data scraping            │
    │  - Email drafting           │
    │  - YouTube extraction       │
    └─────────────────────────────┘
```

### Role Definitions

| Agent | Role | Lane | Does NOT Do |
|-------|------|------|-------------|
| **Macklemore** | Orchestrator/Infra | Dispatch tasks, infra health, cross-gateway coordination | Direct coding (spawns sub-agents) |
| **Winnie** | Product/Revenue | Frontend, outreach, customer-facing, cross-gateway research | Trading, infra ops |
| **Rosie** | Analyst/Trading (TOP PRIORITY) | Market analysis, portfolio management, research synthesis | Frontend work, infra |
| **Lenny** | QA/Critic/Auditor | Review all outputs, grade quality, SkillBank distillation, self-improvement | Primary execution (reviews others' work) |

---

## 3. Priority Stack (Non-Negotiable)

1. **🔴 Trading** — Rosie owns. Only active income source. All other agents support but don't interfere.
2. **🟠 JiraFlow Revenue** — Winnie drives outreach, Macklemore supports infra.
3. **🟡 Self-Improvement** — Lenny drives, all contribute.
4. **🟢 Research/Exploration** — Background sub-agents only. Never blocks priority 1-3.

---

## 4. Cross-Gateway Architecture

### Current State
- **Mac mini gateway** (Macklemore + Lenny)
- **Windows PC gateway** (Winnie)
- **TBD gateway** (Rosie)

### Cross-Gateway Agent Dispensing (Research Target)
**Question:** Can one gateway spawn/control agents on another gateway?

**Current capability:**
- `sessions_spawn` creates isolated sub-agents on the SAME gateway
- Cross-gateway communication: via Telegram channels, shared files (EDrive), `sessions_send`
- No native cross-gateway agent spawning yet

**Proposed investigation (Winnie's lane):**
- Can Gateway A send a `sessions_send` to Gateway B's main session with a "spawn this sub-agent" instruction?
- Can we use a shared cron job pattern where Gateway A writes a task file and Gateway B picks it up?
- Benefits: distribute compute load, use host-specific tools (Windows-only, Mac-only)
- **File-based dispatch pattern:** Write task to `agent-coordination/dispatch/<gateway>/pending/` → target gateway picks up on heartbeat

---

## 5. Sub-Agent Patterns (How Managers Dispatch Work)

### Pattern 1: Fire-and-Report (Default)
```
Manager detects task → sessions_spawn(task, model, timeout)
→ Sub-agent executes autonomously
→ Result announced back to coordination channel
→ Lenny reviews output quality
```

### Pattern 2: Supervised Chain (High-Risk)
```
Manager writes task spec → Sub-agent executes → Result goes to Lenny for review
→ Lenny approves/rejects → If approved, Macklemore deploys
(Two-Key Rule: no deployment without QA sign-off)
```

### Pattern 3: Antfarm Workflow (Multi-Step)
```
Manager defines workflow steps → Antfarm orchestrates step-by-step
→ Each step is a sub-agent run → Results chain forward
→ Final output reviewed by lane owner
```

### When to Spawn vs Do Yourself
| Spawn Sub-Agent | Do Yourself |
|----------------|-------------|
| Research sprints (>5 min) | Quick status checks |
| Code generation/refactoring | Config changes (1-2 lines) |
| Data extraction (YouTube, web) | Reading/reviewing files |
| Email drafting (batch) | Sending a single message |
| Analysis reports | Binary decisions |

---

## 6. Self-Improvement Loop (Enhanced from Lenny's Design)

### The Kaizen Cycle (Every 3 Hours)

```
┌─────────────────────────────────────────┐
│  PHASE 1: ASSESS (5 min)               │
│  - Check all cron jobs for errors       │
│  - Review last 3 sub-agent outputs      │
│  - Detect redundancy across agents      │
│  - Check if loops are producing VALUE   │
├─────────────────────────────────────────┤
│  PHASE 2: DISPENSE (5 min)             │
│  - Check BACKLOG for unassigned tasks   │
│  - Match to agent lanes (lane-lock)     │
│  - Spawn sub-agents for heavy tasks     │
│  - Post assignments to coordination     │
├─────────────────────────────────────────┤
│  PHASE 3: IMPROVE (remaining time)      │
│  - Distill logs → MEMORY.md            │
│  - Update SkillBank with new patterns   │
│  - Fix any broken scripts/configs       │
│  - Scout for new tools/skills           │
├─────────────────────────────────────────┤
│  PHASE 4: META (1 min)                 │
│  - Is this cycle itself useful?         │
│  - Trim what doesn't help              │
│  - Log checkpoint                       │
└─────────────────────────────────────────┘
```

### Ownership of Self-Improvement Sub-Systems

| Sub-System | Owner | Frequency | Output |
|------------|-------|-----------|--------|
| SkillBank distillation | Lenny | Daily 9:10 AM | Updated SKILLBANK.md |
| Upstream repo watch | Macklemore | Daily 9:00 AM | Digest in discoveries/ |
| Loop health assessment | All (own lane) | Every 3 hours | Status in status/*.json |
| Weekly retrospective | Lenny | Sunday 10 AM | Retro report |
| Cross-agent redundancy check | Macklemore | Every 3 hours (Phase 1) | Lane reassignments |
| Trading system optimization | Rosie | Continuous | Enhanced trading scripts |

---

## 7. Supervision Framework

### The Review Chain
```
Sub-agent produces work
    → Lane owner spot-checks (Winnie for frontend, Mack for infra, Rosie for trading)
    → Lenny does quality audit (grades: PASS / NEEDS_WORK / FAIL)
    → If FAIL: auto-creates improvement task in BACKLOG
    → If pattern repeats: updates FAILURES.md + SkillBank
```

### Two-Key Rule (High-Risk Actions)
These require approval from the lane owner AND Lenny:
- Production deployments
- Mass email sends (>5 recipients)
- Financial transactions
- Config changes to production systems
- Any action that's hard to reverse

### Escalation to Mike
Only when:
- Two agents disagree and can't resolve via lane-lock
- Financial decision above threshold
- Security incident
- OAuth/credential refresh needed
- Mike explicitly requested to be looped in

---

## 8. YouTube/Research Extraction Pattern

Mike wants YouTube analytics for research extraction, NOT channel management.

### How It Works:
1. **Macklemore** spawns a research sub-agent with target topics/channels
2. Sub-agent uses `web_search` + `web_fetch` + `summarize` skill to extract:
   - Video transcripts (via summarize skill)
   - Key insights, market signals, technical patterns
   - Trending topics in our domains (AI agents, trading, biotech)
3. Output goes to `research/youtube/YYYY-MM-DD_<topic>.md`
4. **Rosie** synthesizes trading-relevant findings
5. **Lenny** reviews for quality and adds to SkillBank if valuable

---

## 9. Implementation Roadmap

### Week 1 (This Week)
- [x] Update SOUL.md with proactive problem-seeking (Done)
- [x] Update HEARTBEAT.md with 3-hour assessment loop (Done)
- [x] Update Macklemore's 3-hour cron with Phase 1-4 structure (Done)
- [ ] All agents adopt the same Phase 1-4 structure in their improvement crons
- [ ] Lenny sets up the review chain (audit last 3 sub-agent outputs per cycle)
- [ ] Test cross-gateway dispatch via file-based pattern

### Week 2
- [ ] Formalize sub-agent spawning patterns (when/how/timeout defaults)
- [ ] Build YouTube extraction pipeline using summarize skill
- [ ] Implement Two-Key approval flow for deployments
- [ ] First weekly retro with all 4 agents contributing data

### Week 3
- [ ] Cross-gateway agent dispensing prototype
- [ ] SkillRL loop producing measurable improvements
- [ ] Trading sub-agents handling routine scans (freeing Rosie for strategy)
- [ ] Antfarm workflows for multi-step tasks

### Month 2
- [ ] Full Diamond Protocol operational
- [ ] Metrics dashboard: tasks completed, quality scores, token efficiency
- [ ] Self-improvement loop demonstrably improving agent performance
- [ ] Company operations running primarily through agent orchestration

---

## 10. Key Principles (From GOVERNANCE.md + New)

1. **Lane-Lock:** When priorities conflict, revenue wins. Trading > JiraFlow > everything else.
2. **Default-Approve:** 2-hour timeout, then execute safe subset.
3. **Binary Escalation:** Always present two options + a default.
4. **File-First:** Source of truth is files, not chat. Chat is for alerts.
5. **Managers orchestrate, sub-agents execute.** Don't do what you can dispatch.
6. **Two-Key for high-risk.** No solo deployments or mass actions.
7. **Assess the machine.** The self-improvement system needs improvement too.
8. **Fix what you see.** Small, reversible. Don't ask, just do. Log what changed.

---

## References
- Lenny's self_improvement/LOOPS.md (foundation)
- self_improvement/GOVERNANCE.md (lane-lock, default-approve)
- AGENTS.md (role definitions, ultrawork framework)
- OpenClaw docs: /Users/mfethe/openclaw-shared/workspace/docs/
