# AGENTS.md insert — Stacked PRs standard (for Rosie to fold in)

> **Status:** Authored by Lenny 2026-08-10. Rosie owns the fold into `AGENTS.md`
> (Path B: branch + review). This is the exact block to insert into the
> **Git Workflow Policy** section, as a subsection after "Choosing Path A vs Path B".
> QA note: it is worded to NOT contradict Path A/B — it adds a *third* rule for
> dependent-layer sequences, leaving Path A (small atomic) and Path B (large/risky)
> intact. Sensitive-path carve-out is preserved per-layer.

---

## Stacked PRs (multi-step feature work) — Team Standard

> **Standard (2026-08-10, deployed fleet-wide):** For a *sequence of dependent
> layers* (each layer depends on unmerged work below it), use **GitHub stacked PRs
> via `gh stack`** (one PR per layer, each based on the layer below it, whole chain
> landing on trunk). This is the DEFAULT for multi-step feature work where layers
> are dependent. Independent tasks stay **parallel** on separate branches — do NOT
> stack independent work.

### When to stack
- One feature decomposes into dependent logical layers (shared types/schema at the
  bottom → API routes → UI on top).
- Your next step depends on work not yet merged — build on it instead of waiting.
- An agent completes one task and starts the next that builds on it — one PR per task.

### When NOT to stack
- Tasks are independent → parallel branches (stacking independent work = overhead).
- Cross-fork or GitHub Desktop (unsupported).

### Workflow (one layer = one task = one PR)
```
gh stack init                 # start (trunk = repo default; override --base)
gh stack add <branch>         # next layer on top of current HEAD
gh stack push && gh stack submit --auto   # create PRs (--auto = non-interactive/headless)
gh stack sync                 # BEFORE submit/merge — keep layers current with trunk
gh stack merge                # merge bottom-up ONLY
```

### Rules
- **Merge bottom-up only.** Merging top merges everything below; merging mid-stack
  re-targets the PRs above.
- **One layer = one logical unit** — one agent, one task, one PR. Don't merge
  several concerns into one branch.
- **Sync before submit/merge** (`gh stack sync`/`rebase`). Conflict: resolve → `git add`
  → `--continue` (git rerere is auto-on; exit code 3 = rebase conflict).
- **Non-interactive/headless agents:** always `gh stack submit --auto` (+ `--open`
  if PRs should be ready for review); never expect TUI prompts.
- **Sensitive-path carve-out applies per-layer:** auth/security/billing/db-migration/CI
  layers in a stack still require Path B review, same as a standalone change.
- **Concurrency guardrail:** one agent owns a layer at a time; two agents never edit
  the same worktree/branch (existing anti-collision rules carry over unchanged).

### Tooling & prerequisites (team standard)
- `gh stack` = GitHub's official stacked-PR extension (`gh extension install github/gh-stack`).
  **Verified fleet-wide on gh 2.86.0 + gh-stack v0.1.0** (the GitHub docs' `gh ≥ 2.90`
  bar is conservative; the real check is `gh stack --help` loads). Install required on
  any host before first use.
- **`gstack` (~/.claude/skills/gstack) is a DIFFERENT tool** — it's the browser-QA /
  dogfood / ship-review framework. **gh-stack = PR stacking; gstack = QA/dogfood review.**
  Use gh-stack for stacking dependent PRs; don't confuse the two.
- Full reference lives in the `stacked-prs` skill on all five harnesses
  (OpenClaw, Claude Code, Codex, OpenCode, Hermes).

---

## Verification record (Lenny, 2026-08-10)

Deployed `stacked-prs` SKILL.md (sha256 `7c28395c8878`, 9227 bytes) fleet-wide:

| Host | Harness dirs | Status |
|---|---|---|
| Hub (this box) | `.openclaw/workspace/skills` (repo) | ✅ |
| **Rosie** (100.72.176.67) | `.openclaw/workspace/skills`, `.claude`, `.codex`, `.config/opencode`, `.agents` | ✅ all 5 @ 7c2839 |
| **Winnie** (100.99.101.117, Win) | `.claude`, `.codex`, `.config/opencode`, `.agents`, `.openclaw/workspace/skills` | ✅ all 5 @ 9227B |
| **Airy** (100.91.204.10) | `.claude`, `.codex` (no openclaw/agents skills dirs present) | ✅ both @ 7c2839 |

Fixes applied vs. original Rosie draft:
1. **Version gate corrected** — removed `gh ≥ 2.90 required` hard block (empirically
   works on 2.86); replaced with "extension present + `gh stack --help` loads."
2. **gstack disambiguation** added — prevents agents conflating gh-stack (PR stacking)
   with gstack (browser QA/dogfood).
3. `stack` must be invoked as `gh stack`, not bare `stack` (binary not on PATH).
