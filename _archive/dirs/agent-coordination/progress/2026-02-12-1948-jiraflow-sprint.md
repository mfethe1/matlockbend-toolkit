# JiraFlow 15-min sprint — 2026-02-12 19:48 (ET)

## Goal
Quick code-quality/security win in JiraFlow.

## Change shipped
- Fixed Bandit `S311` warning in canary model routing by replacing `random.randint()` with `secrets.randbelow()`.
  - File: `src/jiraflow/ai/registry.py`
  - Rationale: traffic routing isn’t crypto-critical, but using `secrets` avoids weak-RNG warnings and is just safer/cleaner.

## Verification
- `uv run ruff check src/jiraflow/ai/registry.py` ✅
- `uv run pytest -q --ignore=tests/integration -m "not slow"` ✅ (1323 passed, 447 skipped)

## Commit
- `8fd0b22` — Fix canary routing RNG to satisfy Bandit S311
