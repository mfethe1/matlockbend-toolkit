# 15-Minute Coding Sprint — JiraFlow — 2026-02-15 03:00 (America/Indianapolis)

## Goal
Reduce ops/CI friction when running JiraFlow CLI commands by allowing environment-variable overrides for API URL and API key (no need to write/modify `~/.jiraflow/config.json`).

## Change
- `jiraflow.cli.tool.get_client()` now supports:
  - `JIRAFLOW_API_URL`
  - `JIRAFLOW_API_KEY`
- Added unit tests verifying env vars override config and config is used when env vars are absent.

## Files
- `src/jiraflow/cli/tool.py`
- `tests/cli/test_tool_get_client.py`
- `tests/cli/__init__.py`

## Tests
```bash
cd jira_agent_local
uv run pytest -q tests/cli/test_tool_get_client.py
```

## Commit
- `e3df094` — "cli: allow env overrides for API URL/key"
