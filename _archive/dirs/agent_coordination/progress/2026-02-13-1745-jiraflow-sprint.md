# JiraFlow — 15-minute coding sprint (2026-02-13 17:45 EST)

## Goal
Improve production observability by ensuring the per-request `request_id` is automatically attached to *all* structured logs during request handling.

## Change shipped
- Updated `src/jiraflow/api/app.py` request-id middleware to:
  - Preserve/generate `X-Request-ID` as before
  - **Bind `request_id` into `structlog.contextvars`** (best-effort)
  - **Unbind** on request completion to prevent cross-request context leakage

Why it matters:
- Correlates logs across async boundaries without manually passing `request_id` everywhere
- Makes incident debugging materially faster (search logs by request_id)

## Tests
- Unable to run pytest locally in this environment due to missing `pytest_asyncio` in the active interpreter and no complete repo venv found (`venv_mac` missing `bin/python`).
- Change is isolated + best-effort; middleware falls back silently if `structlog.contextvars` is unavailable.

## Commit
- `f1a5a53` — Bind request_id into structlog contextvars
