# Log Monitor Report — 2026-02-21 12:02 PM

## Alert: Invalid Model Causing Mass Cron Failures / Priority: HIGH / Pattern: `Error: Unknown model: google-antigravity/gemini-3.1-pro` / Count: 38 / Action: Update the model in cron configuration or `openclaw.json` to a valid model (e.g., `openai-codex/gpt-5.3-codex` or `anthropic/claude-sonnet-4-6`).

## Alert: OpenAI Codex API Rate Limit reached / Priority: MEDIUM / Pattern: `FailoverError: ⚠️ API rate limit reached` / Count: 1 / Action: Wait for cooldown (currently 47m) or switch default model to a different provider.

## Alert: `openclaw cron list` Command Slowness / Priority: MEDIUM / Pattern: Slow execution of `openclaw cron list` / Count: 3 / Action: Monitor gateway RPC performance. Gateway was recently restarted which might help, but slowness persists.

## Alert: Local Memory Search Provider Misconfigured / Priority: LOW / Pattern: `Memory search provider is set to "local" but no local model file was found` / Count: 1 / Action: Switch to a remote provider or install `node-llama-cpp` and configure a local model path.

## Alert: Gateway Service Configuration Issues / Priority: LOW / Pattern: Gateway uses Node from NVM / Count: 1 / Action: Install system Node 22+ and migrate away from version managers to prevent service breakage during updates.

## Health Summary
- **Gateway:** Running (PID 74604), uptime 2m (recently restarted), RPC probe OK.
- **Disk:** 16% used (186GB free) — healthy.
- **Logs:** Rate limit errors detected for `openai-codex`.
