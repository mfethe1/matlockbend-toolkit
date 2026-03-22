# ERRORS.md

## 2026-03-02

### bidcraft — `tests/integration/agent-api.test.ts` (12 tests FAIL)
- **Root cause:** All 12 failures are `TypeError: fetch failed` / `ECONNREFUSED 127.0.0.1:3000` — no dev server running at test time.
- **Category:** Infra-dependency (server not started before integration suite).
- **Fix:** Either (a) add a `globalSetup` that spins up `next dev` before the suite, or (b) exclude `tests/integration/` from the nightly no-server run and gate it to a separate server-required job.
- **Unaffected:** 164 unit tests passed, 19 skipped. All logic-layer tests healthy.

### jira_agent_local — Python pytest (SKIP — env not installed)
- **Root cause:** `ModuleNotFoundError: No module named 'jiraflow'` — package not installed in system Python 3.14 PATH.
- **Category:** Env setup (missing `pip install -e .` or venv activation).
- **Fix:** Add `uv run pytest` or `python -m pytest` within the correct venv. Track as env-setup gap, not logic regression.

## 2026-03-01
- **Failure:** Tier1 nightly no-LLM integration tests (`tests/test-memu-hardening.sh`) failed.
  - Endpoint `/delete-by-prefix` returned `404 Not Found`.
  - Expected `422` for mismatched prefix, got `404`.
  - Result: 5 passed, 3 failed.
