# 15-minute sprint — FermWare Controller — 2026-02-10 11:45 (ET)

## Goal
Small revenue-supporting UX win for demos: make `fermware sim run --jsonl-path <path>` work even when parent directories don’t exist.

## Change shipped
- Simulator CLI now auto-creates parent directories for `--jsonl-path`.
- Added test coverage to prevent regression.

## Files changed
- `projects/fermware-controller/src/fermware/simulator/cli.py`
- `projects/fermware-controller/tests/test_cli.py`

## Verification
- `pytest -q` (15 tests) ✅

## Notes
This improves demo ergonomics (CI + scripts can write artifacts into nested output folders without pre-creating them).
