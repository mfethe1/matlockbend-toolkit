# JiraFlow — 15-minute sprint (2026-02-10 19:15 ET)

## Goal
Unblock local test runs by fixing missing test-only dependencies and cleaning up pytest config.

## Changes shipped
- Added **fakeredis** to `pyproject.toml` dev extras so `tests/conftest.py` can import `fakeredis.aioredis`.
- Registered pytest `slow` marker in `pyproject.toml` to avoid `PytestUnknownMarkWarning` for stress tests.

## Validation
- `pytest -q tests/core/test_config_allowed_origins.py` ✅ (3 passed)

## Commit
- `test: add fakeredis dev dependency and pytest slow marker` (9850051)

## Notes / Next
- Full suite still requires additional infra deps (DB/redis/etc.), but core unit tests now run without immediate import errors.
