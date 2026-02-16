# JiraFlow 15-Minute Sprint (2026-02-12 01:01 EST)

## Task Chosen
Harden auth email handling to be case-insensitive and whitespace-tolerant for registration/login.

## Why This Matters
This is a revenue-protection onboarding fix: users often sign up/login with mixed-case emails or accidental spaces. Without normalization, duplicate accounts and failed logins increase signup friction and support burden.

## Shipped Changes
- Added `normalize_email()` helper in `src/jiraflow/api/routes/auth.py`
- Registration now:
  - Applies normalized email for rate limiting
  - Checks duplicates using case-insensitive lookup (`func.lower(UserModel.email)`)
  - Persists normalized email to DB
- Login now:
  - Applies normalized email for rate limiting
  - Looks up users case-insensitively
- Added test coverage in `tests/api/test_auth.py`:
  - `test_register_duplicate_email_is_case_insensitive`
  - `test_login_with_mixed_case_email_succeeds`

## Validation
Command run:

```bash
.venv/bin/pytest tests/api/test_auth.py -q
```

Result: **22 passed**

## Commit
`fix(auth): normalize emails for case-insensitive register/login`
