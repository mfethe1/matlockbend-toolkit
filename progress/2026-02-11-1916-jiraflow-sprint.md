# 15-Minute Coding Sprint — JiraFlow

**Time:** 2026-02-11 19:16 EST  
**Project:** JiraFlow (`jira_agent_local`)  
**Focus:** Auth reliability / token validation hardening

## What I shipped
Implemented a defensive JWT datetime-claim parser in `src/jiraflow/auth/jwt.py`:
- Added `_coerce_datetime_claim()` to normalize `exp`/`iat` claims into UTC datetimes.
- Handles datetime objects, numeric values, and numeric strings safely.
- Raises explicit `JWTError` on malformed or missing claims.

Added auth edge-case tests in `tests/auth/test_jwt.py`:
- Verifies `verify_token()` accepts integer-string NumericDate claims.
- Verifies invalid non-numeric `iat` claims are rejected.

## Why it matters
This tightens token parsing behavior and reduces brittle failures when claim formats vary across issuers or serialization boundaries.

## Validation
Ran:
```bash
uv run pytest -q tests/auth/test_jwt.py
```
Result: **30 passed**.

## Commit
- **SHA:** `71834fc`
- **Message:** `auth: harden JWT claim parsing and add edge-case tests`
