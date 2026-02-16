# JiraFlow 15-Minute Sprint (2026-02-12 00:46 EST)

## Task Chosen
Harden MFA backup code verification by canonicalizing user-entered backup codes before hashing.

## Why this matters
MFA backup code entry should be tolerant to formatting differences (case, dashes, spaces/extra separators), reducing login friction and support burden.

## Changes shipped
- Updated `src/jiraflow/auth/mfa.py`
  - Added `_normalize_backup_code(code: str)` to canonicalize input to uppercase alphanumeric.
  - Updated `hash_backup_code()` to hash normalized input.
  - Simplified `verify_mfa_code()` to pass raw code into centralized normalization logic.
- Added tests in `tests/auth/test_mfa_backup_code.py`
  - Verifies equivalent hashes across case/delimiter variants.
  - Verifies hash changes when code actually changes.

## Tests run
```bash
./.venv/bin/pytest -q tests/auth/test_mfa_backup_code.py tests/auth/test_password.py
```
Result: **28 passed**.

## Commit
- Message: `fix(auth): normalize MFA backup codes before hashing`
