---
name: "stacked-prs"
description: "Chain of small dependent PRs via GitHub stacked PRs and gh stack. Use when work builds on unmerged work or a task sequence has dependent layers."
---

# Stacked PRs (GitHub `gh stack`)

Break large code changes into a chain of smaller, dependent pull requests that are reviewed and merged independently. Each pull request in the stack targets the branch of the pull request below it; the whole chain lands on a single trunk branch (usually `main`).

```
   ┌── feat/frontend     → PR #3 (base: feat/api-endpoints)  ← top
  ┌── feat/api-endpoints → PR #2 (base: feat/auth-layer)
 ┌── feat/auth-layer     → PR #1 (base: main)               ← bottom
main (default base branch)
```

## When to use

Use stacked PRs when:
- One feature decomposes into dependent logical layers: shared types / DB schema at the bottom, then API routes, then UI on top.
- Your next task depends on work that has not merged yet — keep building instead of waiting.
- An AI agent completes one task and starts the next that builds on it: one PR per task, each based on the one below (GitHub explicitly recommends stacks for high-volume AI-generated code).
- The current branch is already large enough to review — split it.

**Do NOT stack when:**
- Tasks are independent — use parallel separate branches; stacking independent work is pure overhead.
- Working across forks (cross-fork stacks are not supported).
- Using GitHub Desktop (not supported).

## Key principle

If code in one layer depends on code in another, the dependency must live in the same branch or a lower one. Foundational changes go in lower branches; code that depends on them goes higher. Each PR shows only the diff for its layer (changes between its branch and the branch below it).

## Prerequisites

- GitHub CLI `gh` and Git 2.20+ (authenticated: `gh auth login`). **Verified on this fleet: gh-stack v0.1.0 works with gh 2.86.0.** (GitHub docs state 2.90.0+, but that is a conservative bar; the real check is that the extension runs and `gh stack --help` loads.)
- Install the extension: `gh extension install github/gh-stack` (run once per host).
- Verify it is present: `gh extension list` should show `gh stack  github/gh-stack`.
- AI coding agents: optionally `gh skill install github/gh-stack` (official skill for Copilot-class agents).
- The `stack` binary is invoked as `gh stack`, NOT a bare `stack` command.

> ⚠️ Distinguish from `gstack` (~/.claude/skills/gstack, a QA/dogfood browser framework). **gh-stack = PR stacking.** **gstack = browser QA/ship review.** They are different tools; use gh-stack for stacking dependent PRs.

> ⚠️ Public preview — commands and behavior are subject to change. When in doubt, check `gh stack <cmd> --help` or https://docs.github.com/en/pull-requests/get-started/about-stacked-prs

## Daily workflow

### 1. Create a stack
```shell
gh stack init              # interactive: names your first branch (trunk = repo default, override with --base <branch>)
# ... write code, commit ...
gh stack add BRANCH-NAME   # new branch on top of current HEAD (must be on the topmost branch)
# ... write code, commit ...
gh stack push              # push all branches in the stack
gh stack submit            # create PRs, each with correct base; linked as a stack on GitHub
```

One-shot: `gh stack add -Am "message"` stages all changes (including untracked), commits, and creates the next branch in one step. Use `-um` for tracked files only, `-m` for already-staged commits. Without a branch name, `-m` auto-generates one in date-slug format (e.g. `03-24-add_login`). `-A` and `-u` are mutually exclusive.

`gh stack submit`: in interactive terminals opens a full-screen editor (deselect branches with Ctrl+X, submit all with Ctrl+S, `o` opens a PR in browser). Non-interactive/CI: pass `--auto` (auto-generated titles; new PRs created as **drafts** unless `--open`).

### 2. Inspect and navigate
```shell
gh stack view              # all branches, PR links, statuses, latest commit (--short, --json)
gh stack checkout 7        # by stack number, PR number, PR URL, or branch name; bare picker = all stacks local+remote
gh stack switch            # interactive picker within the stack
gh stack up / down         # move toward top / toward trunk
gh stack top / bottom / trunk
```

### 3. Sync and rebase (do this before submitting or merging)
```shell
gh stack sync              # fetch origin → reconcile remote stack → fast-forward trunk → cascade rebase → push + sync PR state
gh stack rebase            # pull from remote + cascading rebase across the stack
```
- `gh stack init` enables `git rerere` automatically so resolved conflicts are remembered across rebases.
- Server-side cascading rebase is also available from the GitHub UI when the bottom PR merges: remaining branches auto-rebase and re-target the trunk.
- On rebase conflict: resolve files, `git add` them, then `gh stack rebase --continue`. Abort with `--abort`. Exit code 3 = rebase conflict.

### 4. Restructure
```shell
gh stack modify            # interactive TUI; apply with Ctrl+S
gh stack modify --continue # after resolving conflicts
gh stack modify --abort    # restore pre-modify state
```
Operations: `x` drop (branch+PR preserved, commits removed), `d` fold down, `u` fold up, `i`/`I` insert empty branch below/above, Shift+arrows reorder, `r` rename, `z` undo last action. Preconditions: active stack, clean tree, no rebase in progress, no queued merge, linear history. After modifying, run `gh stack submit` to push and rebuild the stack on GitHub (old stack replaced automatically).

`gh stack unstack [stack-number]` — remove stack from local tracking AND unstack on GitHub (merged/merging/queued PRs cannot be removed from a stack). `--local` skips the remote operation. Useful before major restructuring: unstack, then `gh stack init` to rebuild.

### 5. Link existing PRs
`gh stack link` — link already-open PRs into a stack on GitHub without local tracking. Also available in the `submit` editor with Ctrl+B.

### 6. Merge
```shell
gh stack merge             # merge one or more stacked PRs at once
```
**Merge order is bottom-up — always.**
- Merge the top PR → every PR below it merges with it (entire stack).
- Merge a mid-stack PR → PRs below merge too; PRs above stay open and automatically re-target the stack's base branch.
- Stacks are merge-queue aware and support merge commit, squash, and rebase merge methods (history equals merging each PR individually bottom-up).
- Merging via API requires the asynchronous merge API for stacks.

### 7. Aliases
`gh stack alias` creates a short alias (default `gs`, e.g. `gs push`); `gh stack alias --remove` to undo; Windows needs manual setup.

## Rules and CI behavior

- Merge requirements are determined by the **bottom PR's base branch** (typically `main`).
- Branch protection rules (e.g. CODEOWNER approvals) are enforced on **every** PR in the stack, including mid-stack PRs that don't target the default branch.
- CI checks triggered on the default branch run for **all** PRs in the stack, not just the bottom one.
- Programmatic support: webhooks include a `stack` object in `pull_request` events; REST API can list/create/extend/dissolve stacks; GraphQL exposes read-only `stack` fields.

## Environment

| Variable | Values | Notes |
|---|---|---|
| `GH_STACK_THEME` | `auto` (default), `light`, `dark` | Force palette in SSH/tmux when background detection fails |

## Exit codes (for automation)

| Code | Meaning |
|---|---|
| 0 | Success |
| 1 | Generic error |
| 2 | Not in a stack, or stack not found |
| 3 | Rebase conflict |
| 4 | GitHub API failure |
| 5 | Invalid arguments/flags |
| 6 | Branch belongs to multiple stacks — disambiguation required |
| 7 | Rebase already in progress |
| 8 | Stack locked by another process |
| 9 | Stacked PRs not enabled for this repository |
| 10 | Modify session interrupted — recovery required |

## Agent guardrails

- **One layer = one logical unit.** One agent, one task, one PR per layer. Don't merge several concerns into one branch.
- **Bottom-up merge only.** Merging out of order breaks the stack.
- **Sync before submit/merge.** Run `gh stack sync` or `gh stack rebase` to keep layers current with the trunk.
- **Non-interactive terminals:** use `gh stack submit --auto` (+ `--open` if PRs should be ready for review); don't expect TUI commands (`modify`, bare `submit`, `checkout` picker) to prompt.
- **After any `gh stack modify`:** always `gh stack submit` to reflect changes on GitHub.
- **Conflict flow:** resolve → `git add` → `--continue`. `rerere` remembers resolutions; never force-reset a stack branch without checking `gh stack view` first.
- **Independent work stays parallel:** only dependent layers get stacked.
- Keep each layer small and focused — a stack exists so reviewers see tiny diffs, not to multiply review surface.

## Sources

- https://docs.github.com/en/pull-requests/get-started/about-stacked-prs
- https://docs.github.com/en/pull-requests/get-started/stacked-prs-quickstart
- https://docs.github.com/en/pull-requests/reference/stacked-prs-cli-commands
- Extension: https://github.com/github/gh-stack