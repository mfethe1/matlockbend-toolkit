# Log Monitor Report — 2026-02-21 06:02 PM

## Alert: Invalid model in configured fallbacks causing recurring cron failures / Priority: HIGH / Pattern: `Error: Unknown model: google-antigravity/gemini-3.1-pro` / Count: 38 / Action: Remove the invalid model from primary/fallback model lists and keep only supported providers (e.g., `google-antigravity/gemini-3-flash`, `openai-codex/gpt-5.3-codex-spark`, `anthropic/claude-opus-4-6`, etc.), then resume rotations.

## Alert: Cron execution timeouts / Priority: MEDIUM / Pattern: `Error: cron: job execution timed out` / Count: 27 / Action: Identify the jobs whose payloads run longer than their windows and apply per-job timeout/queue/load adjustments (increase runtime budget or split the task), then monitor for reduced 3+ repeated timeouts.

## Alert: API provider rate-limit/cooldown cascade / Priority: MEDIUM / Pattern: `Error: All models failed ... (rate_limit)` / Count: 8 / Action: Rotate usage away from cooled-down profiles and stagger provider usage; avoid bursty cron fan-out while cooldown is active and verify auth profile health for openai-codex, anthropic, and google-antigravity providers.

## Health Summary
- **Cron list check:** `openclaw cron list` was read; no jobs currently have `consecutiveErrors >= 2`.
- **Gateway runtime:** Service is running, pid `102193`, `%MEM ~5.6`, uptime `04:11`, probe OK, bind `127.0.0.1:18789`.
- **Disk usage:** `df -h / /home` both under 85% usage (healthy).
- **Recent log errors:** `/home/michael-fethe/.openclaw/logs/` (last 100 lines) did not contain new high-signal runtime errors outside existing known patterns.
- **openclaw doctor:** repeated warnings remain for rate-limit cooldowns, non-standard gateway runtime-node path, and system node-version mismatch; no new unique blocker beyond these known issues.
- **Gateway restart/crash:** no crash/restart event observed in the last active interval; previous warning about stale service config remains.
