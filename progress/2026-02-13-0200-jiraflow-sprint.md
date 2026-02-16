# JiraFlow 15-min sprint — 2026-02-13 02:00 ET

## Goal
Prevent subtle CORS misconfig caused by trailing slashes in `ALLOWED_ORIGINS`.

## Shipped
- `Settings.allowed_origins` parser now normalizes URL-like origins by stripping trailing `/`.
- Added unit test coverage for the new normalization behavior.

## Why it matters
Many hosting/env systems accidentally set `ALLOWED_ORIGINS` values like `https://app.example.com/`, which does **not** match the browser's origin `https://app.example.com` and causes confusing CORS failures.

## Tests
- `uv run pytest -q tests/core/test_config_allowed_origins.py`

## Commit
- `1faa1fb` — Normalize ALLOWED_ORIGINS by trimming trailing slashes
