# 2026-02-10 06:45 — FermWare Controller — 15-min sprint

## Goal
Quick, shippable CLI improvement for demos/testing: allow simulator JSONL tag streams to be written directly to a file.

## Change shipped
- Added `--jsonl-path <file>` option to `fermware sim run`.
  - Writes OPC-like tag snapshots as JSONL to the given file.
  - Mutually exclusive with `--jsonl` (stdout) and `--summary-json`.
- Added tests covering:
  - successful file output
  - rejection of conflicting `--jsonl` + `--jsonl-path`

## How to use
```bash
fermware sim run --duration-hours 0.1 --dt-seconds 1 --seed 0 --jsonl-path tags.jsonl
```

## Tests
```bash
make PYTHON=.venv/bin/python test
```

## Commit
- `fa1d2dd` — fermware-controller: add --jsonl-path output option
