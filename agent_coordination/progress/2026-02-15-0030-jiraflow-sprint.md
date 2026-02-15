# JiraFlow — 15-minute sprint (2026-02-15 00:30 ET)

## Goal
Tighten production probe behavior by ensuring **all** public health/probe endpoints are explicitly non-cacheable.

## Change shipped
- Added `Cache-Control: no-store, max-age=0` to:
  - `GET /version`
  - `GET /startup`
- Updated tests to assert the header is present.

## Why this matters
These endpoints are polled by monitoring and can sit behind proxies/CDNs. Making them non-cacheable avoids stale “healthy/ready/version” responses during incidents.

## Tests
- `uv run pytest -q tests/api/test_health.py`

## Commit
- `876f767` — `health: disable caching for /version and /startup probes`
