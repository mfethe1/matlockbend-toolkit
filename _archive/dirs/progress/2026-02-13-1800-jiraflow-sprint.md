# 2026-02-13 18:00 — JiraFlow 15-min sprint

## Goal
Unify MFA backup code handling so we reliably accept both formatted (`XXXX-XXXX-XXXX`) and unformatted input, and avoid drift between multiple backup-code generators.

## Changes shipped
- `src/jiraflow/auth/mfa.py`
  - Removed duplicate `generate_backup_codes()` implementation.
  - Reused canonical `generate_backup_codes()` from `jiraflow.auth.password` (formatted codes).
  - Added `normalize_backup_code()` and made `hash_backup_code()` format-insensitive (strips dashes, uppercases).
  - Simplified verification path to hash the raw user input (normalization happens in one place).
- Added unit tests: `tests/auth/test_mfa_backup_codes.py`
  - Verifies normalization + hash are insensitive to formatting/case/whitespace.

## Why this matters (impact)
- Prevents subtle MFA failures when the UI shows formatted codes but backend expects raw codes.
- Removes duplicate logic that could drift (security/auth reliability improvement).

## Tests
- `pytest -q tests/auth/test_password.py tests/auth/test_mfa_backup_codes.py`

## Commit
- `2e23131` — "Unify MFA backup code hashing + accept formatted codes"
