# JiraFlow 15-min Sprint (2026-02-12 23:30 ET)

## Goal
Quick win: make it trivial to validate required JiraFlow env/settings locally and in deploy environments.

## Shipped
- Added Makefile targets:
  - `make check-config` → runs `python scripts/check_config.py` (Pydantic settings validation; no network calls)
  - `make env-template` → prints a minimal required env template via `--print-env-template`
- Updated `make help` output accordingly.

## Why it matters
Fast, repeatable “fail-fast” config checks reduce deploy/debug time (especially when staging/prod vars are incomplete).

## Commands
- `make env-template`
- `make check-config`

## Tests
- Ran: `make env-template` (verified output)

## Commit
- `8a2daff make: add check-config/env-template helpers`
