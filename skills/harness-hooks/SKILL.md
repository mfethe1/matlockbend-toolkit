---
name: harness-hooks
description: "Master harness hooks system for all CLI coding agents (Claude Code, Codex, OpenCode, Gemini CLI, Auggie, Pi). Implements 3-layer determinism, TTSR (Time Traveling Streamed Rules), DEPS planning framework, async long-polling, Socratic deep interview, tri-model synthesis, Action-Selector security, and artifact-driven development. Use when: routing complex tasks across multiple harnesses, enforcing planning gates, running long-duration agent tasks, or applying security hardening to agent execution."
metadata:
  openclaw:
    emoji: "🔱"
---

# Harness Hooks System

This skill governs how all CLI coding agent harnesses are configured, routed, and controlled. It applies to: **Claude Code**, **Codex**, **OpenCode**, **Gemini CLI**, **Auggie**, and **Pi**.

---

## 1. Three-Layer Determinism Model

All agent harnesses operate under three layers of behavioral control:

### Layer 1 — Commands (Absolute Certainty)
User-initiated triggers that bypass model routing entirely. The harness executes a predefined script/module BEFORE the LLM receives context.

| Command Trigger | Behavior |
|----------------|----------|
| `@plan` | Force DEPS planning phase before any code execution |
| `@research` | Spawn isolated research sub-agent (read-only) |
| `@interview` | Invoke Socratic Deep Interview protocol |
| `@review` | Security-only mode: no write permissions |
| `@tri` or `/ccg` | Spawn Tri-Model Synthesis (Claude+Codex+Gemini) |
| `@async <task>` | Dispatch long-running task via async polling pattern |

### Layer 2 — Gates (Absolute Certainty)
PreToolUse interceptors. These physically block execution if conditions aren't met.

**Active gates on ALL harnesses:**
- `rm -rf` or `rm -r /` → HARD BLOCK, never execute
- Write to `main` branch directly → BLOCK, require PR
- Modify `.env` / `secrets` files → BLOCK, require explicit confirmation
- External API calls during `@research` mode → BLOCK (read-only enforcement)
- Any shell command during Socratic Interview phase → BLOCK until spec.json exists

**Git checkpoint gate:** Before any destructive operation (bulk file modification, schema change), auto-commit current state as a checkpoint:
```bash
git add -A && git commit -m "[harness-checkpoint] pre-<operation> auto-save"
```

### Layer 3 — Feedback Loops (Variable Certainty)
PostToolUse hooks that inject diagnostic context back into the LLM's context window.

After every file write, automatically run:
1. Type-checker (if TypeScript: `tsc --noEmit`)
2. Linter (if configured: `eslint` / `prettier --check`)
3. Relevant test suite (`npm test -- --testPathPattern=<modified-file>`)

Output is appended to context. The agent interprets failures and retries — this is probabilistic but guided.

---

## 2. Universal Hook Lifecycle Schema

Standard lifecycle events across all supported harnesses:

| Hook Event | Timing | Purpose | Supported By |
|-----------|--------|---------|-------------|
| `SessionStart` | Workspace init | Load project context, git status, inject env vars, establish Conductor state | Claude, Gemini, Codex |
| `UserPromptSubmit` | Before prompt compile | Magic keyword detection (`@plan`, `@async`), inject active spec context, log timestamp | Claude, Gemini, OpenCode |
| `PreToolUse` | Before any tool call | Security gate: block unauthorized tools, prevent injection, create git checkpoint | ALL |
| `PostToolUse` | After tool success | Trigger type-check/lint/test, append stdout/stderr to context window | ALL |
| `PhaseGate` | After LLM response | Parse plan.md, verify phase completion criteria, block until criteria met | OpenCode, Codex |
| `TTSR-Check` | Real-time stream monitor | Abort stream if deprecated API / banned pattern detected, inject rule, retry | Claude, Pi |
| `RalphRetry` | On failure loop / context near-full | Analyze verification state, generate error-aware retry prompt, backup transcript | Claude, Gemini |

---

## 3. TTSR — Time Traveling Streamed Rules

TTSR achieves **zero-token rule injection** — rules live outside the context window until the exact moment they're needed.

### How it works:
1. Define rules as regex triggers mapped to specific correction text
2. Monitor the LLM's output stream in real-time
3. If a forbidden pattern appears in the stream → **abort generation immediately**
4. Inject the relevant rule into context as a high-priority system message
5. Auto-retry the request — rule now active, costs only triggered tokens

### Current active TTSR triggers (add new ones to `~/.openclaw/harness/ttsr-rules.json`):

```json
[
  {
    "id": "no-moment-js",
    "pattern": "moment\\(",
    "rule": "BANNED: Do not use moment.js. Use date-fns or native Date. Import from 'date-fns'.",
    "once_per_session": true
  },
  {
    "id": "no-direct-main-push",
    "pattern": "git push.*origin main",
    "rule": "BANNED: Never push directly to main. Create a feature branch and open a PR.",
    "once_per_session": true
  },
  {
    "id": "no-any-typescript",
    "pattern": ": any[^[]",
    "rule": "RULE: Avoid TypeScript 'any'. Use proper types or 'unknown' with type guards.",
    "once_per_session": true
  },
  {
    "id": "no-console-log-production",
    "pattern": "console\\.log\\(",
    "rule": "RULE: Use the project logger (logger.info/debug/error) instead of console.log.",
    "once_per_session": true
  },
  {
    "id": "no-mock-data-production",
    "pattern": "MOCK|mock_data|fake_key|test_token",
    "rule": "CRITICAL: Never use mock/fake data in production paths. Fail loudly if key/secret is missing.",
    "once_per_session": false
  }
]
```

### Cross-spec compounding:
When a correction is made during a session, the harness should extract the pattern and add it to `ttsr-rules.json` automatically. This is how the system self-improves across projects.

---

## 4. Async Long-Polling Pattern (OMX-style)

**Problem:** Standard MCP/tool calls have ~30s timeouts. Long-running tasks (full test suites, large refactors, CI runs) will crash the agentic loop.

**Solution:** Decouple task initiation from result retrieval.

### Execution flow:

```
1. Agent calls: run_task(prompt)
   → MCP spawns detached background process
   → Returns jobId IMMEDIATELY (< 1 second)
   → Loop continues, no timeout triggered

2. Agent calls: check_status(jobId) in a loop
   → MCP holds connection open for ~25 seconds (under 30s limit)
   → Returns "completed" + full output, OR "running" + recent log tail
   → Agent loops until "completed"
```

### Implementation with OpenClaw exec:

```bash
# Step 1: Start task in background, capture session ID
exec background:true command:"<long_running_task>" → returns sessionId

# Step 2: Poll with controlled wait (don't spam)
process action:poll sessionId:<id> timeout:25000

# If still running: check log tail and loop
process action:log sessionId:<id> limit:20

# On completion: get full output
process action:log sessionId:<id>
```

### When to use async:
- Full test suite execution (> 30s expected)
- Large codebase refactoring
- Compilation of large projects (Rust, Go)
- Cloud deployments (Railway, Cloudflare)
- Any database migration

---

## 5. DEPS Planning Framework

Before ANY code generation on non-trivial tasks, require the agent to complete the DEPS sequence:

### D — Describe
Agent must state: "Here is my understanding of the current codebase state relative to this request."
- For brownfield (existing code): spawn exploration sub-agent to map relevant files
- For greenfield: describe tech stack choices and rationale

### E — Explain
Agent must identify and surface:
- Missing dependencies or conflicting instructions
- Potential failure modes
- What's OUT of scope
- Any ambiguous requirements

### P — Plan
Generate a `plan.md` (or append to existing) with:
```markdown
## Task: [description]
## Status: PLANNING

### Phase 1: [name]
- [ ] Step 1.1: [atomic action]
- [ ] Step 1.2: [atomic action]
**Verification:** [what proves this phase is done]

### Phase 2: [name]
...
```

### S — Select
For parallel tasks, rank by:
1. Estimated completion steps (fewer = higher priority)
2. Dependency order (blocking tasks first)
3. Risk level (lower risk first when in doubt)

The `PhaseGate` hook enforces that an agent cannot move from Phase N to Phase N+1 until verification criteria are met.

---

## 6. Socratic Deep Interview Protocol

Trigger with `@interview` or `/deep-interview` before complex feature requests.

**Activates when:** vague, multi-concern, or high-stakes requests are detected.

**Effect:** All write permissions suspended until `spec.json` is generated.

### Ambiguity categories the interview targets:

| Category | What it probes |
|----------|---------------|
| **Parameter Underspecification** | Missing data schemas, formats, critical variables |
| **Value Ambiguity** | Subjective terms ("faster", "modern", "better") |
| **Constraint Conflict** | Contradictory requirements (real-time + serverless, etc.) |
| **Entity Disambiguation** | Same name across frontend/backend/db |

### Interview mechanics:
- One question at a time (never multiple questions in one message)
- Continuous ambiguity score: `1 - (weighted clarity average)`
- **Gate:** Progress to planning only when ambiguity score ≤ 20%
- Persona shifts every ~5 questions: Contrarian → Simplifier → Ontologist

### Output artifact:
```json
// spec.json — immutable source of truth, never modified during execution
{
  "goal": "...",
  "context": "...",
  "decisions": [...],
  "requirements": [...],
  "out_of_scope": [...],
  "tasks": [...]  // only this layer can flex
}
```

**Bounded Adaptation rules** (during execution):
- Goal/Context/Decisions/Requirements → **LOCKED**
- Tasks → **append-only** (completed tasks never modified)
- New sub-tasks → max depth 1 (no sub-sub-tasks spawned autonomously)
- If deeper derivation needed → circuit breaker, escalate to human

---

## 7. Tri-Model Synthesis (/ccg)

Leverage each model's comparative advantage for complex full-stack features.

**Trigger:** `@tri`, `/ccg`, or "use all models"

### Role assignment:

| Model | Role | Strengths Used |
|-------|------|---------------|
| **Claude (Orchestrator)** | Architecture, decomposition, synthesis | Deep reasoning, structured analysis |
| **Codex (Backend Worker)** | Backend impl, DB schema, security audit | Deterministic coding standards |
| **Gemini (Frontend Worker)** | UI/UX components, documentation, content | Speed, multimodal, creative |

### Execution pattern:

```bash
# Step 1: Claude decomposes and delegates
claude --print "Decompose this task into backend spec + frontend spec. Output two JSON blocks."

# Step 2: Parallel workers (background + PTY)
exec pty:true background:true command:"codex exec '<backend_spec>'" → sessionId_backend
exec pty:true background:true command:"gemini '<frontend_spec>'" → sessionId_frontend

# Step 3: Collect artifacts
process action:log sessionId:<backend> → backend_output
process action:log sessionId:<frontend> → frontend_output

# Step 4: Claude synthesizes
claude --print "Reconcile these artifacts: [backend_output] [frontend_output]. Cross-validate API contracts. Output unified PR description."
```

### Cross-validation checks before synthesis:
- Backend API shape matches frontend data fetching
- Type definitions consistent across boundary
- No conflicting dependencies introduced
- Security vulnerabilities from Codex audit resolved

---

## 8. Action-Selector Security Pattern

For sensitive environments (production deploys, database ops, secret handling):

**Principle:** LLM acts as a routing switch only — never sees raw tool output.

```
User Intent → LLM (classifies intent) → Whitelisted action from approved list
                                      → Tool executes
                                      → Output → isolated evaluation container
                                      → Sanitized result → LLM continues
```

**The LLM never ingests raw external data directly.** This blocks prompt injection from:
- Malicious code in repos being reviewed
- Poisoned API responses
- Crafted error messages in log files

### Approved action whitelist (configure per project):
```yaml
# .openclaw/harness/action-policy.yaml
allowed_tools:
  - read_file
  - write_file
  - run_tests
  - git_commit
  - git_push_branch  # not main

blocked_tools:
  - shell_exec_raw   # use parameterized commands only
  - network_fetch    # in review/research mode
  - env_read         # sensitive env vars in PR review mode
```

### Mode permissions:
| Mode | Allowed | Blocked |
|------|---------|---------|
| `@research` | read, search, web_fetch | write, shell, git |
| `@review` | read, run_tests | write, push |
| `@build` | all | push to main |
| `@deploy` | all + push | — |

---

## 9. Artifact-Driven Development

Context window fills fast. Passing chat history to sub-agents causes drift. Instead: pass artifacts.

### Required artifacts:
- `plan.md` — current execution plan with phase/step status
- `spec.json` — immutable requirements (from Socratic interview or manual authoring)
- `HANDOFF.json` — structured state passed between agents (see below)

### Agent handoff schema (A2A structured payload):
```json
{
  "from_agent": "codex",
  "to_agent": "claude",
  "task_id": "feat/auth-module",
  "execution_state": "completed",
  "modified_files": ["src/auth/handler.ts", "prisma/schema.prisma"],
  "api_contracts": {
    "POST /api/auth/login": { "body": "...", "response": "..." }
  },
  "test_results": { "passed": 42, "failed": 0 },
  "errors": [],
  "next_step": "frontend agent should implement login form using this contract"
}
```

Pass `HANDOFF.json` path, not full chat history, when delegating to next agent.

---

## 10. Progressive Disclosure (AGENTS.md as Index)

**Rule:** AGENTS.md / CLAUDE.md must stay under 300 lines. It's an index, not an encyclopedia.

### Structure for harness workspace files:
```markdown
# [Agent Name] Workspace

## Critical Directives (always loaded)
[< 20 lines of absolute rules]

## Project Context
[Auto-populated from repo scan]

## Advanced Rules (load on demand)
- Complex problem-solving: READ rules/complex-problem-solving.md
- Database operations: READ rules/db-ops.md
- Security review: READ rules/security-review.md
- API integration: READ rules/api-integration.md
```

### Directory structure for scoped rules:
```
.openclaw/
  harness/
    ttsr-rules.json          # TTSR regex triggers
    action-policy.yaml       # allowed/blocked tools
    rules/
      complex-problem-solving.md
      db-ops.md
      security-review.md
      api-integration.md
    commands/
      plan.sh                # @plan command
      interview.sh           # @interview command
      tri.sh                 # @tri synthesis command
```

---

## 11. Self-Evolving Rules (Compound Interest Engineering)

When a developer issues a correction during a session, the harness:
1. Detects the correction pattern (UserPromptSubmit hook)
2. Generalizes the lesson to a rule
3. Writes to `.openclaw/harness/ttsr-rules.json`
4. Never repeats the same mistake in any future session

**Example:**
- Human says: "Don't use axios, use fetch"
- Harness extracts: `{ pattern: "import axios", rule: "Use native fetch() instead of axios" }`
- Appends to ttsr-rules.json with `once_per_session: true`

This is the "Compound Interest" model — Day 1 the agent follows generic standards; Day 30 it's internalized team-specific preferences automatically.

---

## 12. Routing Decision Matrix

| Task Characteristics | Route To | Config |
|---------------------|----------|--------|
| Simple 1-file edit, known change | `edit` tool directly | No agent |
| Multi-file refactor, context needed | `auggie` or `claude` | `--print --permission-mode bypassPermissions` |
| Long-running build/compile/test | Any agent + **async polling** | `background:true` |
| Full-stack feature | **Tri-model synthesis** (`/ccg`) | 3 parallel agents |
| Security audit / code review | `codex` or `claude` in `@review` mode | No write permissions |
| Research / web intelligence | Sub-agent in `@research` mode | No write permissions |
| Vague / ambiguous request | **Socratic interview** first | Block writes until spec.json |
| Production deploy / DB migration | **Action-Selector** + explicit approval | Whitelist only |

---

## 13. NOOP / Failure Policies

- If same fix attempt fails **twice** → switch approach entirely, do not retry same path
- If 3+ identical TTSR triggers fire → the rule is too broad; refine the regex
- If Socratic interview exceeds 15 rounds → surface to human with current ambiguity breakdown
- If async job fails 3x → disable and escalate with: failure mode, attempted fixes, exact human action needed
- Bad agent output → **do not patch it**. Diagnose root cause, reset, rerun from scratch (anti-slop)
