---
name: coding-platforms
description: "Use advanced CLI coding agents (Auggie, OpenCode) for complex development tasks. Use `auggie` for Augment code assistance and `opencode` for OpenCode agent tasks. Prefer these over raw `edit` for multi-file refactors or when deep context awareness is needed."
metadata:
  openclaw:
    emoji: "🛠️"
    requires:
      bins: ["auggie", "opencode"]
---

# Coding Platforms (Auggie & OpenCode)

Use these specialized CLI agents when you need dedicated coding engine to handle complex tasks with deep codebase understanding.

---

## Auggie (Augment CLI)

**Best for:** Deep repository understanding, context-aware refactors, answering architecture questions using Augment's semantic index.

### One-shot (print mode):
```bash
auggie -p "Refactor src/utils.ts to use the new logging pattern"
auggie -p "Explain how the auth flow works in this repo"
```

### Background PTY (longer sessions):
```bash
exec pty:true background:true command:"auggie 'Refactor the billing module'"
process action:log sessionId:<id>
```

### With async polling (tasks > 30s):
```bash
exec pty:true background:true command:"auggie 'Full auth module refactor with tests'"
# Poll in 25s windows
process action:poll sessionId:<id> timeout:25000
process action:log sessionId:<id> limit:20
```

**Key flags:**
- `-p, --print` — One-shot mode (essential for quick tasks)
- `-w <path>` — Workspace root (defaults to git root)
- `-m <model>` — Select specific model

---

## OpenCode

**Best for:** Quick coding tasks, PR reviews, OpenCode-specific agent workflows.

### Run a task:
```bash
opencode run "Create a new component for the user profile"
opencode run -m anthropic/claude-sonnet-4-6 "Fix the bug in the login handler"
```

### With DEPS planning (for complex tasks):
Before running, ensure a `plan.md` exists or prepend `@plan` to trigger planning:
```bash
opencode run "@plan Build a complete authentication system with JWT refresh tokens"
```

### Background PTY (full TUI or long tasks):
```bash
exec pty:true background:true command:"opencode"
exec pty:true background:true command:"opencode run '<long_task>'"
process action:poll sessionId:<id> timeout:25000
```

### With oh-my-opencode (ultrawork mode):
```bash
opencode run "ulw add authentication to the Next.js app"
```

**Key commands:**
- `opencode run "message"` — Execute a prompt
- `opencode pr <number>` — Checkout and review a PR
- `opencode stats` — Usage/costs

---

## 3-Layer Determinism (Both Agents)

### Hard Gates (PreToolUse)
- Never allow `rm -rf` or direct push to `main`
- Always auto-checkpoint before bulk edits: `git add -A && git commit -m "[checkpoint]"`
- In `@review` mode: zero write permissions

### Feedback Loops (PostToolUse)
After file writes, automatically run:
1. Type-check: `tsc --noEmit`
2. Lint: `eslint <file>` or `prettier --check`
3. Tests: `npm test -- --testPathPattern=<file>`

Append output to context window. Agent interprets and fixes.

---

## Async Long-Polling (Critical for Large Tasks)

Any task expected > 30 seconds MUST use async pattern to avoid API timeout crashes:

```bash
# 1. Dispatch in background
exec pty:true background:true command:"opencode run '<long_task>'"
# Returns sessionId

# 2. Poll in 25s windows (stays under 30s limit)
process action:poll sessionId:<id> timeout:25000

# 3. If still running, check log tail
process action:log sessionId:<id> limit:30

# 4. Loop until completed, then get full output
process action:log sessionId:<id>
```

---

## Handoff Protocol

When Auggie or OpenCode completes work that feeds into another agent:

Write `HANDOFF.json` before passing to next agent:
```json
{
  "from_agent": "opencode",
  "task_id": "<branch-or-task-name>",
  "execution_state": "completed",
  "modified_files": [...],
  "test_results": { "passed": N, "failed": 0 },
  "errors": [],
  "next_step": "<instructions for receiving agent>"
}
```

Pass the file path, not raw chat history, to the receiving agent.

---

## When to Use These vs. Standard Tools

| Situation | Use |
|-----------|-----|
| Precise single-file change, known edit | `edit` / `write` tool directly |
| Fuzzy multi-file task ("fix the auth bug") | `auggie -p` or `opencode run` |
| Long-running refactor (> 30s) | Background + async polling |
| Context-aware architecture questions | `auggie -p "explain..."` |
| PR review with testing | `opencode pr <number>` |
| Ultrawork autonomous mode | `opencode run "ulw <task>"` |

---

## Anti-Slop Policy
- Bad output → do NOT patch it. Diagnose root cause, reset, rerun with better spec.
- Vague prompts → run `@interview` or write a spec first.
- Same failure twice → switch approach. Don't retry the same broken path.
