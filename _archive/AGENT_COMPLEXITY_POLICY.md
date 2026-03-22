# Agent Complexity Policy & Implementation Spec

This policy strictly enforces the **Levels of Agent Complexity** framework (inspired by Dave Ebbelaar) to prevent over-engineering, reduce token spend, and increase system reliability. 

**Core Directive:** Always use the simplest level of complexity that gets the job done. Agent autonomy should be earned, not assumed.

## 1. The 5 Levels of Agent Complexity

| Level | Pattern | Autonomy | Use Case | Cost/Latency | Reliability |
|-------|---------|----------|----------|--------------|-------------|
| **L1** | **Augmented LLM** | None | Answer is retrievable. Single prompt + RAG + structured output. No loops. | $ / ~1s | Deterministic |
| **L2** | **Prompt Chains** | None | Fixed paths. Multi-step workflows orchestrated by code. No LLM decision loops. | $$ / ~2s | Deterministic |
| **L3** | **Tool-Calling Agent** | Low | Needs a few specific APIs/tools. LLM decides tool order but within a sandbox. | $$$ / ~5s | High |
| **L4** | **Agent Harness** | High | Needs exploration/reasoning (Bash, FS access, web search). E.g., Claude Code, Cursor. | $$$$ / ~30s+ | Medium |
| **L5** | **Multi-Agent** | Max | Needs parallel domain expertise. Orchestrator delegates to specialized L3/L4 workers. | $$$$$ / ~60s+ | Lower |

## 2. Routing & Escalation Protocol

Every new feature, script, or automated workflow MUST begin at **Level 1** or **Level 2**. 
Escalation to **L3, L4, or L5** requires explicit justification in the task spec.

**When to Escalate:**
- Move from L1 → L2 if the task requires multi-step validation or explicit condition branching.
- Move from L2 → L3 if the required information cannot be pre-fetched and the LLM must decide *which* data to fetch dynamically.
- Move from L3 → L4 if the agent must write code, run shell commands, and read arbitrary files to iterate.
- Move from L4 → L5 ONLY if a single L4 agent's context window gets polluted or the task requires two distinct expert personas (e.g., Coding + QA Review).

---

## 3. Hook & CI Implementation Spec

To enforce this policy automatically, we implement a **Pre-Commit Hook / CI Check** that analyzes agent configurations and prompts to ensure complexity budgets are explicitly defined and not exceeded.

### A. CI Pipeline Spec (GitHub Actions / CI)
Create `.github/workflows/agent-complexity-audit.yml` (or equivalent CI pipeline) that runs on every PR:

```yaml
name: Agent Complexity Audit
on: [pull_request]

jobs:
  audit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Run Complexity Linter
        run: |
          # 1. Scan for newly added LLM calls or agents
          # 2. Extract their defined complexity level from metadata/comments
          # 3. Fail the build if L4/L5 agents lack an explicit `complexity-rationale` tag
          # 4. Fail if multi-agent orchestrators do not have timeouts/budgets defined
          bash scripts/complexity-check.sh
```

### B. Pre-Commit Hook Spec
Create `scripts/complexity-check.sh` and add it to Husky / Git hooks:

```bash
#!/bin/bash
# Pre-commit hook to enforce Agent Complexity Policy

echo "Running Agent Complexity Audit..."

# Find all new LLM system prompts or agent instantiations
AGENT_DEFS=$(git diff --cached -G"(Agent|SystemMessage|new ChatOpenAI|claude-code)" --name-only)

if [ -z "$AGENT_DEFS" ]; then
    exit 0
fi

for FILE in $AGENT_DEFS; do
    # Require an explicit complexity level definition
    if ! grep -q "@complexity-level L[1-5]" "$FILE"; then
        echo "❌ ERROR: File $FILE contains agent/LLM logic but lacks a @complexity-level tag."
        echo "Please add a comment like: // @complexity-level L1"
        exit 1
    fi

    # Require a rationale for L4 and L5 agents
    if grep -q "@complexity-level L[4-5]" "$FILE"; then
        if ! grep -q "@complexity-rationale" "$FILE"; then
            echo "❌ ERROR: $FILE defines an L4/L5 agent but lacks a @complexity-rationale."
            echo "L4/L5 agents are expensive and less reliable. Justify the need for high autonomy."
            exit 1
        fi
        
        # Require a strict timeout/budget for high-level agents
        if ! grep -q -E "(timeout|budget|maxTokens|maxSteps)" "$FILE"; then
            echo "❌ ERROR: High-complexity agent in $FILE is missing a hard boundary (timeout/budget/maxSteps)."
            exit 1
        fi
    fi
done

echo "✅ Agent Complexity Audit passed."
exit 0
```

## 4. Developer Workflow Integration
When a developer or agent writes a new automated workflow, they must annotate the code:

```typescript
// @complexity-level L2
// @complexity-rationale Fixed prompt chain for data extraction, no autonomy needed.
async function extractAndFormatData(input) { ... }

// @complexity-level L4
// @complexity-rationale Needs full bash/FS access to explore legacy logs and find root cause.
// @budget maxSteps: 15, timeoutSeconds: 300
async function debugProductionIncident(ticketId) { ... }
```