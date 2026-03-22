# 2026-02-13 15:45 — JiraFlow — 15-minute sprint

## Goal
Fix a subtle worker tracing bug: avoid using a mutable `{}` as the default value for a `ContextVar`, which can be accidentally shared/mutated across tasks.

## Change
- Updated `src/jiraflow/worker/observability.py` to use `default=None` for `_trace_context` instead of `default={}`.
- Added an inline comment explaining why (ContextVar defaults are effectively shared; mutable defaults are risky).

## Why it matters
Prevents potential cross-task trace context bleed / hard-to-debug observability weirdness under concurrent worker load.

## Tests
- `uv run pytest -q` (1203 passed, 447 skipped)

## Commit
- `af0567d` — Fix ContextVar default mutability in worker tracing
