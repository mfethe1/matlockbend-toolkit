# memU tiny spec — API key last_used_at timezone fix (2026-02-20 21:02 ET)

## Audit finding
memU production health now fails for JiraFlow key with DBAPIError:
`can't subtract offset-naive and offset-aware datetimes` when updating `api_keys.last_used_at`.
This blocks writes, including `memory-research` notes.

## Tiny fix
- Make `api_keys.last_used_at` and `updated_at` timezone-aware (`TIMESTAMPTZ`).
- Ensure ORM writes UTC-aware datetimes consistently.
- Add middleware fallback: if key-usage update fails, log warning and continue request (do not hard-fail memory write).

## Acceptance
- `/api/v1/memu/health` returns 200 with valid key.
- `PUT /api/v1/memu/memories` succeeds and records `memory-research` entries.
- Regression test covers naive/aware datetime mix.