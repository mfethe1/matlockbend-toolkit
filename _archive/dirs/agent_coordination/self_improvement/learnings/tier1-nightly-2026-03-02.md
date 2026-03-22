# Tier1 Nightly No-LLM Integration Tests — 2026-03-02 21:04 ET

## Summary

| Suite | Files | Tests | Pass | Fail | Skip | Status |
|-------|-------|-------|------|------|------|--------|
| bidcraft (vitest) | 17 | 195 | 164 | 12 | 19 | ⚠️ PARTIAL |
| bidcraft unit tests | 16 | 183 | 164 | 0 | 19 | ✅ PASS |
| bidcraft integration (agent-api) | 1 | 12 | 0 | 12 | 0 | ❌ FAIL (server not running) |
| packages/buildbid-connectors (jest) | 3 | 6 | 6 | 0 | 0 | ✅ PASS |
| fermware-demo (vitest) | 2 | 8 | 8 | 0 | 0 | ✅ PASS |
| jira_agent_local (pytest) | — | — | — | — | — | ⛔ SKIP (env not set up) |
| memu-oss (pytest) | — | — | — | — | — | ⛔ TIMEOUT (killed) |

## Failures Detail

### bidcraft `tests/integration/agent-api.test.ts` — 12 tests
- All fail with `TypeError: fetch failed` → `ECONNREFUSED 127.0.0.1:3000`
- Tests hit live HTTP endpoints; no dev server was started
- **Not a logic regression** — same failure expected anytime server is absent
- Recommended fix: exclude from no-server nightly OR add globalSetup to launch server

### jira_agent_local Python
- `ModuleNotFoundError: No module named 'jiraflow'`
- System Python 3.14 doesn't have the package installed
- Needs `uv run pytest` in activated venv

## DID / NEXT / RISK

**DID:**
- Ran unit + integration suites across bidcraft, buildbid-connectors, fermware-demo
- Identified 12 infra-dep failures (server not running) vs 0 logic failures
- Logged failures to ERRORS.md

**NEXT:**
- Create ticket/backlog item: gate `tests/integration/agent-api.test.ts` behind a `--server-required` flag or separate CI job
- Fix jira_agent_local pytest env: add `uv run pytest` wrapper in cron
- Retry memu-oss pytest with longer timeout in next run

**RISK:**
- LOW: No logic regressions detected; all 164 bidcraft unit tests pass
- MED: jira_agent_local Python test coverage is effectively blind until env fixed
- LOW: memu-oss timeout may hide real failures
