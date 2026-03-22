# 2026-02-10 12:00 — JiraFlow — 15-minute sprint

## Goal (picked one)
Improve request correlation/debuggability by **preserving an upstream `X-Request-ID`** (from Railway / reverse proxy / client), rather than always generating a new one.

## Change shipped
File: `src/jiraflow/api/app.py`

- Request ID middleware now:
  - Uses incoming `x-request-id` header when present
  - Falls back to generating a UUID when missing/blank
  - Adds a sanity cap (`len <= 128`) to avoid logging/echoing absurdly large IDs
  - Uses `response.headers.setdefault("X-Request-ID", request_id)` so we don’t clobber an existing header

Why it matters:
- Makes server logs + client error reports + proxy traces line up (faster debugging, easier support)

## Tests
- `python3 -m py_compile src/jiraflow/api/app.py`

## Git
- Commit (local clone): `0a484eb` — "Preserve incoming X-Request-ID for request correlation"

Note: committing directly in the SMB-mounted repo (`~/EDrive-mount/Projects/jira_agent`) was hanging (likely due to filesystem/hooks/signing). Workaround was to clone to local disk at `~/workspace/jira_agent_local`, copy the modified file over, and commit there.

## Next (if we do another sprint)
- Add a tiny unit/integration test asserting that an incoming `X-Request-ID` is echoed back in the response header.
- Consider also honoring common proxy headers (e.g., `X-Amzn-Trace-Id`) and mapping them into `X-Request-ID`.
