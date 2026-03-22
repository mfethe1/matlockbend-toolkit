# Macklemore review — autoresearch integration

Reviewed commit: `e563ff5fa`

## Findings / challenged assumptions
- The initial runner assumed the requested agent CLI already existed in `PATH`; failure mode was a late shell error instead of an explicit preflight check.
- Agent and verification commands were unbounded; a hung CLI or test command could stall the loop indefinitely.
- The loop continued after failures by default, which risks stacking multiple iterations on top of a broken or dirty repo state.
- Docs implied a safe workflow but did not clearly call out clean-worktree / feature-branch expectations, which matters for operability and rollback.
- The runner records iteration results, but the original docs/template were light on rollback/risk notes, making post-run triage weaker.

## Low-risk improvements implemented
- Added agent CLI existence checks before the loop starts.
- Added `--agent-timeout` and `--verify-timeout` with timeout-aware result capture (`124` + timeout note).
- Added `--stop-on-failure` to halt on the first failed iteration when desired.
- Added warnings for running on `main` or starting from a dirty worktree.
- Expanded charter/template/docs/site guidance to make the operational guardrails explicit.
- Extended JSONL records with CLI, branch, dirty-start, and timeout metadata for better auditability.

## Files changed
- `AUTORESEARCH.md`
- `docs/autoresearch-integration.md`
- `skills/autoresearch-project-loop/SKILL.md`
- `skills/autoresearch-project-loop/AUTORESEARCH_TEMPLATE.md`
- `skills/autoresearch-project-loop/autoresearch_loop.py`
- `autoresearch-site/index.html`

## Verification
Command:
```bash
python3 -m py_compile skills/autoresearch-project-loop/autoresearch_loop.py
```

Output:
```text
(no output; exit code 0)
```
