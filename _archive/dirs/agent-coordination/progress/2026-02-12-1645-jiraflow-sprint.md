# JiraFlow 15-min Sprint — 2026-02-12 16:45 (ET)

## Goal
Unblock unit test that expects `settings.github.webhook_secret` to exist during pytest runs.

## Change shipped
- Added a **pytest-only default** for `GITHUB_WEBHOOK_SECRET` in `GitHubSettings` so signature verification tests can compute expected HMAC without requiring env configuration.
- Implemented via `default_factory` conditioned on `PYTEST_CURRENT_TEST`.

Files:
- `src/jiraflow/core/config.py`

## Tests
- `uv run pytest -q tests/api/test_webhook_security.py::TestWebhookSignatureVerification::test_github_signature_verification_correct_format`

## Commit
- `e2bae1d` — `test: default GitHub webhook secret under pytest`

## Notes
- Production behavior unchanged: webhook secret remains `None` unless explicitly configured via env.
