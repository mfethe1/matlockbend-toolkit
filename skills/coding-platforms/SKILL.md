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

Use these specialized CLI agents when you need "another pair of eyes" or a dedicated coding engine to handle complex tasks.

## Auggie (Augment CLI)

**Best for:** Deep repository understanding, context-aware refactors, and answering questions about the codebase using Augment's index.

### Usage

**One-shot command (Print mode):**
Use `-p` (print) to run a command and exit.

```bash
# General coding task
auggie -p "Refactor src/utils.ts to use the new logging pattern"

# Ask a question about the codebase
auggie -p "Explain how the auth flow works in this repo"
```

**Interactive Mode (Background PTY):**
For longer sessions where the agent might ask clarifying questions.

```bash
# Start session
bash pty:true background:true command:"auggie 'Refactor the billing module'"
# Monitor with process tool
process action:log sessionId:<id>
```

**Key Flags:**
- `-p, --print`: Run in one-shot mode (essential for quick tasks).
- `-w <path>`: Specify workspace root (defaults to git root).
- `-m <model>`: Select specific model.

---

## OpenCode

**Best for:** Quick coding tasks, PR reviews, and running OpenCode-specific agent workflows.

### Usage

**Run a task:**
```bash
# Simple run
opencode run "Create a new component for the user profile"

# With model specification
opencode run -m anthropic/claude-sonnet-3-5 "Fix the bug in the login handler"
```

**Interactive TUI (Background PTY):**
If you need the full TUI experience or persistent session.

```bash
bash pty:true background:true command:"opencode"
```

**Key Commands:**
- `opencode run "message"`: Execute a prompt directly.
- `opencode pr <number>`: Checkout and review a PR.
- `opencode stats`: Check usage/costs.

## When to use these vs. standard tools?

- **Use `edit`/`write`**: For precise, single-file changes where you know exactly what to do.
- **Use `auggie`/`opencode`**: When the task is "fuzzy" (e.g., "Fix the auth bug", "Refactor this module"), involves multiple files, or requires understanding the broader project context.
