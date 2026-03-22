# 15-Minute Sprint — JiraFlow

## Objective
Harden authentication helper behavior for MFA backup code generation to avoid invalid input and collision edge cases.

## Changes Shipped
- Updated `generate_backup_codes()` in `src/jiraflow/auth/password.py`:
  - Enforce `count > 0` (`ValueError` for zero/negative requests)
  - Generate codes via a set to guarantee uniqueness
  - Added conservative collision guard (`RuntimeError` after bounded attempts)
- Removed no-op entropy call in `generate_api_key()` (`secrets.token_bytes(32)` was unused)

## Test Coverage Added
- `tests/auth/test_password.py`
  - `test_generate_backup_codes_rejects_zero`
  - `test_generate_backup_codes_rejects_negative`

## Verification
- Ran: `.venv/bin/pytest -q tests/auth/test_password.py`
- Result: **24 passed**

## Commit
- `cb13145`
- Message: `auth: enforce positive backup code count and uniqueness guard`

## Impact
- Prevents silent invalid behavior for bad backup-code requests.
- Guarantees unique MFA recovery codes even under rare RNG collisions.
- Small auth hardening win on production-critical JiraFlow path.
