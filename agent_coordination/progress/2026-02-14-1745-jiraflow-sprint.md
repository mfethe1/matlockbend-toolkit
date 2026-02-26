# JiraFlow 15-min Sprint — 2026-02-14 17:45 ET

## Goal
Remove Pydantic v2 deprecation warning in SSO OIDC config (cleanup + forward-compat).

## Change
- Migrated `OIDCConfig` in `src/jiraflow/auth/sso.py` from legacy `class Config` to Pydantic v2 `model_config = ConfigDict(...)`.
- Added `ConfigDict` import.

## Tests
- `uv run pytest -q tests/auth/test_jwt.py::TestAccessToken::test_verify_access_token_wrong_type`
  - Pass ✅
  - Warning count reduced (PydanticDeprecatedSince20 removed; passlib `crypt` deprecation remains).

## Commit
- `9ed3c32` — `fix(sso): migrate OIDCConfig to Pydantic v2 ConfigDict`

## Notes
This is low-risk: config behavior equivalent; primarily removes noise and future-proofs for Pydantic v3.
