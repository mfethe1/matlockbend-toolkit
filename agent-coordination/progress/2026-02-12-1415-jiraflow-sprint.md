# JiraFlow 15-min sprint (2026-02-12 14:15 ET)

## Goal
Quick win that improves user-facing MFA backup code UX + reduces duplicated logic.

## Shipped
- **Unified MFA backup code generation**: `jiraflow.auth.mfa` now imports and uses `jiraflow.auth.password.generate_backup_codes()` (unambiguous, human-friendly `XXXX-XXXX-XXXX` codes).
- Removed duplicate `generate_backup_codes()` implementation in `auth/mfa.py` (and the now-unused `secrets` import).
- Added tests for backup code generation (format, uniqueness, sorting, and input validation).

## Tests
- `make test-fast` (1309 passed, 447 skipped, 2 deselected)

## Commit
- `b88f0b6` — Unify MFA backup code generation with password module

## Notes / Impact
- Backup codes shown to end users during MFA setup are now easier to read/type and avoid ambiguous characters.
- Verification is unchanged because hashing normalizes delimiters/case.
