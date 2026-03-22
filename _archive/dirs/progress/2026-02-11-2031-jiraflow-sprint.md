# 15-Minute Sprint — JiraFlow

**Time:** 2026-02-11 20:31 (America/Indianapolis)
**Focus:** Security hardening / abuse prevention for MFA backup code generation

## What I shipped
Added an upper bound to MFA backup code generation count:
- `generate_backup_codes(count)` now rejects `count > 1000` with a clear validation error.
- Prevents pathological large requests that can consume unnecessary CPU/memory.

## Files changed
- `src/jiraflow/auth/password.py`
  - Added max-count guard and updated docstring.
- `tests/auth/test_password.py`
  - Added `test_generate_backup_codes_rejects_excessive_count`.

## Validation
Ran:
```bash
uv run pytest tests/auth/test_password.py -q
```
Result:
- ✅ 26 passed

## Git
Commit: `7adc9cd`
Message: `auth: cap MFA backup code generation count to prevent abuse`
