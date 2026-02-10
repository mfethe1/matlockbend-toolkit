# FermWare Controller — 15-min Sprint (2026-02-10 12:15 ET)

## Goal
Add a spreadsheet-friendly CSV output mode to the fermentation simulator CLI for demos and customer evaluation.

## Shipped
- Added `--csv-path <file>` to `fermware sim run`.
  - Writes a stable subset of key tags as rows with a header.
  - Auto-creates parent directories (same convenience behavior as `--jsonl-path`).
  - Enforced mutual exclusivity with JSONL output and `--summary-json`.
- Added CLI test coverage verifying CSV file creation + header + at least one row.

## Commands
- Tests: `pytest -q`
- Lint/format/typecheck: `ruff check . && ruff format . && mypy src`

## Notes
This makes it easy to open simulation outputs in Excel/Sheets for quick stakeholder demos (growth curves, DO/pH trends, etc.).
