# JiraFlow 15-minute sprint (2026-02-13 23:15 ET)

## Goal
Make JiraFlow’s remote health check CLI fail loudly when the background worker heartbeat is degraded/missing.

This is revenue-impacting because the API can still look “ready” while automation features (the value prop) are broken.

## Change shipped
- Updated `jiraflow` CLI `health` command to **exit non-zero** when the **worker** status is anything other than `healthy`.
  - Still exits non-zero for `unhealthy` / `not_ready` components as before.
  - Added inline rationale in code.

## Files changed
- `src/jiraflow/cli/tool.py`

## Tests
- `uv run pytest -q tests/test_worker_healthcheck_hook.py tests/core/test_health_worker.py`

## Commit
- `e6b17d9` — `cli: fail health command when worker heartbeat is degraded`

## Next
- (Optional) Add a focused unit test for `jiraflow.cli.tool.health` exit codes using `click.testing.CliRunner` + mocked httpx client.
