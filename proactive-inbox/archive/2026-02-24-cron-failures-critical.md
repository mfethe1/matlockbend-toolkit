# Critical Finding: 2026-02-24 - Cron Job Failures and Gateway Node Mismatch

## Status
- **Urgency:** Critical
- **Agent:** Lenny (main)
- **Date:** 2026-02-24

## Findings
Four critical cron jobs have been disabled due to persistent timeout errors and node module mismatch issues:
1. **Evening Commit — QA/Health (5PM)** (`e602f724-36af-4124-abc6-006bb79bf120`)
2. **Memory Sweeper — Macklemore slot** (`28c52249-8480-46b5-9cea-e12539df5eea`)
3. **Memory Sweeper — Winnie slot** (`f3526ce9-cc56-4af2-b1ae-0a6b680e8003`)
4. **Memory Sweeper — Lenny slot** (`e54c0be4-c561-4fd7-8033-3307fea16b6d`)

All four jobs reported `cron: job execution timed out` in their last runs. Additionally, the memory sweeper logs show repeated `ERR_MODULE_NOT_FOUND` errors (specifically missing `tool-loop-detection-D7w0itwC.js`), indicating a corrupted or mismatched OpenClaw installation relative to the running gateway.

## Environment Issue
The gateway is currently running using a Node version manager path:
`/home/michael-fethe/.nvm/versions/node/v22.22.0/bin/node`

`openclaw gateway status` warns that this can break after upgrades and recommends running `openclaw doctor --repair`.

## Action Taken
- Disabled the failing cron jobs to prevent further resource waste and error accumulation.
- Created this finding to alert the team.

## Required Action
- Michael needs to run `openclaw doctor --repair` and potentially restart the gateway to resolve the module loading issues.
- Investigate why these jobs are timing out (the default 180s timeout may be too short for the complex logic they are executing, or they are getting stuck due to the module errors).
- Re-enable the jobs once the gateway environment is stabilized.
