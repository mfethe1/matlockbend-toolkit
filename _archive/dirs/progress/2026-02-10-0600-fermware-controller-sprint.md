# FermWare Controller — 15-minute sprint (2026-02-10 06:00)

## Goal
Add a machine-readable simulator output mode for scripting/demo pipelines.

## Change shipped
- Added `--summary-json` flag to `fermware-sim run` to emit a single JSON summary object containing:
  - steps
  - duration_hours
  - dt_seconds
  - organism
  - final (last OPC-like tag snapshot)
- Added validation: `--jsonl` and `--summary-json` are mutually exclusive.

## Tests
- `pytest -q` (14 passed)

## Commit
- `dadaa9f` — `fermware-controller: add --summary-json simulator output`

## Notes / next
- This makes it easier to integrate the simulator into a web demo/API where we want one final state payload without streaming JSONL.
