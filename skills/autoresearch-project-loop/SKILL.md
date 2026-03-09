# autoresearch-project-loop Skill

## Description
Bring Karpathy-style `autoresearch` loops to any project repo (not just model training).

This skill runs **small autonomous improvement cycles**:
1) pick one scoped improvement,
2) implement it,
3) run verification,
4) keep only passing changes,
5) log results and continue.

Use this when you want steady project progress without big risky rewrites.

## What this adds
- A reusable loop runner (`autoresearch_loop.py`)
- Standardized project charter (`AUTORESEARCH.md`)
- JSONL run logs under `.autoresearch/`
- Agent-agnostic execution (`codex`, `claude`, or `opencode`)

## Files
- `skills/autoresearch-project-loop/autoresearch_loop.py`
- `skills/autoresearch-project-loop/AUTORESEARCH_TEMPLATE.md`

## Quick Start
1. Add an `AUTORESEARCH.md` to a target repo from the template.
2. Run:
```bash
python3 /Users/mfethe/openclaw-shared/workspace/skills/autoresearch-project-loop/autoresearch_loop.py \
  --repo /path/to/repo \
  --agent codex \
  --iterations 5 \
  --verify "npm test -- --passWithNoTests"
```

## Notes
- This runner does **not** auto-commit by default. Use your normal branch/PR process.
- For best results, keep each iteration small and test-gated.
- If verification fails, the iteration is marked failed in `.autoresearch/runs/*.jsonl`.
