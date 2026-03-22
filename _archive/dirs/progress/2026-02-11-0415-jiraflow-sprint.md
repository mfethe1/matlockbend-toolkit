# 15-Minute Sprint — JiraFlow

## Task Chosen
Improve MFA backup-code usability and reduce lockout/support risk by removing ambiguous characters from generated recovery codes.

## What I Shipped
- Updated `generate_backup_codes()` to use an unambiguous alphabet:
  - Excluded: `0`, `O`, `1`, `I`
- Kept existing format: `XXXX-XXXX-XXXX`
- Returned sorted codes for stable, deterministic ordering.
- Added test coverage to enforce ambiguous-character exclusion.

## Files Changed
- `src/jiraflow/auth/password.py`
- `tests/auth/test_password.py`

## Validation
- Ran: `.venv/bin/pytest tests/auth/test_password.py -q`
- Result: **25 passed**

## Commit
- `dc9590f`
- Message: `auth: generate unambiguous MFA backup codes`

## Impact
- Lowers manual-entry errors during account recovery.
- Reduces avoidable MFA lockouts and potential support friction in onboarding/recovery flows.
