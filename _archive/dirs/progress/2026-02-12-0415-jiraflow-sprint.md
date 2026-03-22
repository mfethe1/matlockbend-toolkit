# JiraFlow 15-minute sprint (2026-02-12 04:15 ET)

## Goal
Quick win: reduce Pydantic v2 deprecation warnings in SSO code by migrating class-based `Config` to `ConfigDict`.

## Change
- Updated `OIDCConfig` in `src/jiraflow/auth/sso.py`:
  - Replaced inner `class Config` with `model_config = ConfigDict(...)`
  - Added `ConfigDict` import

This keeps behavior the same while aligning with Pydantic v2+.

## Tests
- `uv run pytest -q tests/auth/test_sso.py::TestOIDCConfig::test_oidc_config_creation`

## Commit
- `398cfe0` chore(sso): migrate OIDCConfig to Pydantic v2 ConfigDict
