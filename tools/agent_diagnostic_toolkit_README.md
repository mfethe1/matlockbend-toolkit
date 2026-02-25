# Agent Diagnostic Toolkit

CLI: `tools/agent_diagnostic_toolkit.py`

## Commands
- `health-check --port 18789 --window-hours 6`
  - process check
  - port reachability
  - recent LLM/API failure rate proxy from cron run events
  - structured error scan + error log scan
  - pass/fail summary
  - alert state with exponential backoff in `artifacts/diagnostics/alert_state.json`

- `cron-query --job <name> --status ok|error --start <ISO> --end <ISO> --limit 50`
  - filter cron run history by job/status/time range

- `cron-persistent-failures --window-hours 6 --threshold 3`
  - flags jobs failing 3+ times in a 6h window

- `cron-clean-stale --max-running-hours 2 [--apply]`
  - detects jobs stuck in running state >2h
  - with `--apply`, auto-marks as error in `~/.openclaw/cron/jobs.json` (backup is written)

- `logs [--event x] [--level error] [--contains y] [--hours 1] [--limit 200] [--alias errors-last-hour] [--json]`
  - unified log viewer over gateway/node logs
  - quick alias: `errors-last-hour`

- `model-status`
  - configured primary + fallback chain
  - plugin connections (enabled plugins)
  - recent observed provider/model counts from run metadata

- `canary --expected-provider openai-codex --expected-model gpt-5.3-codex`
  - checks latest successful run metadata against expected provider/model
  - catches silent auth fallback behavior

- `dashboard`
  - unified view: cron reliability, token usage proxy, storage sizes, provider counts

## Notes
- Uses local OpenClaw paths under `~/.openclaw`.
- JSON output is suitable for piping to monitoring tools.
