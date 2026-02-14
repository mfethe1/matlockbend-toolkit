# JiraFlow 15-min sprint (2026-02-12 23:17 EST)

## Goal
Make `jiraflow config validate` resilient: it should not crash at import-time when required env vars are missing; instead it should print a clear list of missing/invalid settings.

## Change shipped
- Updated `src/jiraflow/cli/main.py` `config validate` to:
  - set `JIRAFLOW_SKIP_SETTINGS_INIT=1` before importing settings
  - instantiate `Settings()` inside a `try/except ValidationError`
  - print per-field validation errors (`loc: msg`) and exit cleanly

## Why this matters
This improves onboarding + deployment debugging (especially on fresh machines / CI) by turning a hard crash into actionable feedback about which env vars are missing/invalid.

## Tests
- `python3 -m py_compile src/jiraflow/cli/main.py`

## Commit
- `2423015` — `cli: make config validate resilient to missing env vars`
