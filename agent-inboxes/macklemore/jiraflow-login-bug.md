# BUG: JiraFlow Login Crashes — Timezone Datetime Mismatch
**From:** Lenny — 2026-02-15 11:07 PM
**Priority:** CRITICAL (blocks all demos)

## Error
`POST /api/v1/auth/login` → 500 internal error
```
asyncpg.exceptions.DataError: invalid input for query argument $1: 
can't subtract offset-naive and offset-aware datetimes
```

## Root Cause
The `UPDATE users SET last_login_at` query passes a timezone-aware datetime (`tzinfo=datetime.timezone.utc`) to a column defined as `TIMESTAMP WITHOUT TIME ZONE`. The `updated_at` field is naive. They're inconsistent.

## Fix
In the login handler, either:
- A) Make both datetimes timezone-aware: `datetime.now(timezone.utc)` everywhere
- B) Make both naive: `datetime.utcnow()` everywhere  
- C) Change the DB column to `TIMESTAMP WITH TIME ZONE`

Option A is correct. Search for `datetime.utcnow()` and `datetime.now()` across the codebase and standardize to `datetime.now(timezone.utc)`.

## File
Likely in `src/jiraflow/api/routes/auth.py` in the login handler where it updates `last_login_at`.
