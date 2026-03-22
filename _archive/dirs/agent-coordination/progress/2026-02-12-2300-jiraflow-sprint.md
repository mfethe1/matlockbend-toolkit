# JiraFlow – 15-minute sprint (2026-02-12 23:00 EST)

## Goal
Remove duplicated FastAPI `Exception` handler so JiraFlow consistently uses the standardized error middleware (includes request_id, validation formatting, and consistent schema).

## Changes shipped
- Removed the redundant `@app.exception_handler(Exception)` in `src/jiraflow/api/app.py`.
- JiraFlow now relies solely on `setup_error_handlers(app)` for exception handling.

## Why it matters
- Avoids ambiguous/competing exception handler registration order.
- Ensures consistent error response shape for clients + easier support/debugging (request_id).

## Tests
Ran:
- `pytest -q tests/api/test_health.py tests/api/test_health_routes.py tests/api/test_middleware_exemptions.py`

Result: **13 passed**.

## Commit
- `bd13ed9` — `api: remove duplicate Exception handler; rely on standardized errors`
