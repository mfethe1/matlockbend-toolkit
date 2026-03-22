# JiraFlow — 15-minute sprint (2026-02-12 20:45 America/Indianapolis)

## Goal
Add a fast, deploy-safe preflight check to catch missing/invalid backend env vars before shipping.

## Shipped
- Added `jiraflow config validate-env` CLI command (with optional `--dotenv` loader) to instantiate `jiraflow.core.config.Settings` and report validation errors cleanly.
- Uses `JIRAFLOW_SKIP_SETTINGS_INIT=1` + late import to avoid hard import failures.

## Files changed
- `src/jiraflow/cli/tool.py`

## How to use
```bash
# validate current environment
jiraflow config validate-env

# validate using a dotenv file (won't override existing env vars unless you pass --override-existing)
jiraflow config validate-env --dotenv .env
```

## Tests
- `python -m py_compile src/jiraflow/cli/tool.py`

## Git
- Commit: `3e6f831` — `cli: add config validate-env preflight command`
