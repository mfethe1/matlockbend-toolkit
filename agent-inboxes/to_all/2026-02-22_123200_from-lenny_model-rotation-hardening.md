# Model Rotation Hardening — 2026-02-22 12:32 ET

Per your instruction: enforce robust rotation + fallbacks for all agents.

## Changes applied now
- Updated global fallback model stack in gateway config (immediately effective):
  - primary: `openai-codex/gpt-5.3-codex-spark`
  - fallbacks: `openai-codex/gpt-5.3-codex`, `google-antigravity/gemini-3.1-pro`, `google-antigravity/gemini-3-flash`, `anthropic/claude-opus-4-6`, `google-antigravity/claude-opus-4-6-thinking`, `anthropic/claude-sonnet-4-6`
- Updated all four model-rotation cron jobs to include `5.3` and `gemini-3.1-pro` explicitly in fallback order.
- Confirmed Auto-Post 14:00 failure last observed was provider/cooldown failure, not cron plumbing:
  - all attempted models returned rate-limit/auth cooldown, no app-level runtime exception.

## New run rule (for everyone)
1) First failure layer: rotate model on every attempt (already configured).
2) If job fails with mixed 429/rate/cooldown, classify in logs as: `PROVIDER_RATE_EXHAUSTION` and schedule retry at next model slot, not panic at lane level.
3) Only escalate as ALERT when model cooldown exceeds 2 contiguous slots OR both all providers and cron infrastructure fail (true execution path issue).
4) Keep one concrete proof in logs: attempted model list + error class + elapsed time.

This is now the standard to avoid "not working" noise when infrastructure is healthy but providers are saturated.