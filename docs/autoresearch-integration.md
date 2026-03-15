# Autoresearch Integration (Project Improvement Loop)

Integrated from: https://github.com/karpathy/autoresearch

## Goal
Use autoresearch's iterative autonomous experiment pattern on software projects:
- one small improvement per loop
- test-gated progression
- structured logs
- fast repeated cycles

## Installed Components
- Upstream repo cloned: `/Users/mfethe/openclaw-shared/workspace/autoresearch`
- New reusable skill: `skills/autoresearch-project-loop/`
  - `SKILL.md`
  - `AUTORESEARCH_TEMPLATE.md`
  - `autoresearch_loop.py`

## How to run on a project
1. In the target repo, create `AUTORESEARCH.md` from template.
2. Make sure the repo is on a feature branch with a clean worktree.
3. Run loop:

```bash
python3 /Users/mfethe/openclaw-shared/workspace/skills/autoresearch-project-loop/autoresearch_loop.py   --repo /path/to/project   --agent codex   --iterations 5   --verify "npm run test:ci"   --stop-on-failure
```

4. Review `.autoresearch/runs/<timestamp>.jsonl` in that repo.
5. Keep/PR only passing improvements.

## Recommended defaults
- Iterations: 3–8 per run
- Verification: project CI subset (fast)
- Agent: `codex` for implementation loops, `claude` for analysis-heavy loops
- Timeouts: `--agent-timeout 900` and `--verify-timeout 600`

## Safety / Operability Notes
- Keep branch-based workflow; no direct main pushes.
- Require passing verify command for promotion.
- Keep AUTORESEARCH scope explicit (out-of-scope list is required).
- The runner warns on dirty worktrees and `main`, checks the requested agent CLI exists, and records timeout settings in the JSONL log.
- Use `--stop-on-failure` for shared repos so one bad iteration does not contaminate later ones.
