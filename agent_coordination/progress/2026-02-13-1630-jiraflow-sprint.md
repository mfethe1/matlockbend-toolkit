# JiraFlow 15-min sprint — 2026-02-13 16:30 (America/Indianapolis)

## Goal (high impact)
Improve production debuggability by ensuring we **log failed requests** with the same correlation metadata as successful requests (duration + request_id), even when an exception is thrown before a response exists.

## Change shipped
- Updated FastAPI request logging middleware to:
  - capture `request_id` once (from `request.state.request_id`)
  - on exception: log `request_failed` with method/path/duration/request_id/error/error_type then re-raise
  - on success: keep existing `request_completed` log, but re-use captured `request_id`

Files:
- `jira_agent_local/src/jiraflow/api/app.py`

## Tests
Attempted to run:
- `pytest -q tests/api/test_request_id.py`

Result:
- Fails to start due to missing dependency in the host python env: `ModuleNotFoundError: No module named 'pytest_asyncio'` (from `tests/conftest.py`).

## Commit
- `57668d6` — `api: log request failures with request_id + duration`

## Notes / impact
This makes incident triage substantially faster because exceptions now emit a structured log record with correlation id and timing, rather than silently skipping the standard request log line.
