# Fix: Invalid Model in All 4 Model Rotation Cron Jobs

## Alert: `google-antigravity/gemini-3.1-pro` is hardcoded in all 4 rotation slots / Priority: CRITICAL / Pattern: `Error: Unknown model: google-antigravity/gemini-3.1-pro` / Count: 38 in last 24h / Action: Update all 4 cron job payloads to replace `gemini-3.1-pro` with `gemini-3-flash` (or remove it entirely)

## Root Cause
The model `google-antigravity/gemini-3.1-pro` does not exist as a valid provider model. It was introduced into the rotation payloads and re-injected into the live config every 6 hours, causing cascading failures whenever the primary model is unavailable and the system falls through to this invalid fallback.

## Currently affected (still live in config)
```
agents.defaults.model.fallbacks = [
  "openai-codex/gpt-5.3-codex",
  "openai-codex/gpt-5.3-codex-spark",
  "google-antigravity/gemini-3.1-pro",    ← INVALID
  "google-antigravity/gemini-3-flash",
  "google-antigravity/claude-opus-4-6-thinking",
  "anthropic/claude-sonnet-4-6"
]
```

## Affected cron jobs (all 4 rotation slots)
1. **Model Rotation — 00:00** (`ec8efdcf-d36e-4285-bdc6-d7674a74cc27`) — slot A
2. **Model Rotation — 06:00** (`1a78181a-43f0-4e31-80ca-4ec09f8ba039`) — slot B
3. **Model Rotation — 12:00** (`7cb48c5f-423a-4687-9522-8bf0332ef4ed`) — slot C
4. **Model Rotation — 18:00** (`1d2e32c7-8fe1-4a34-a64c-cf0b953a6ca1`) — slot D

## Fix (2 steps, <2 min)
### Step 1: Immediate config fix
```bash
openclaw config set agents.defaults.model.fallbacks '["openai-codex/gpt-5.3-codex","openai-codex/gpt-5.3-codex-spark","google-antigravity/gemini-3-flash","google-antigravity/claude-opus-4-6-thinking","anthropic/claude-sonnet-4-6"]'
```

### Step 2: Update all 4 cron job payloads
For each job ID above, update the payload message to replace `google-antigravity/gemini-3.1-pro` with `google-antigravity/gemini-3-flash` (or remove it to avoid duplication with the existing `gemini-3-flash` entry).

**Without Step 2, the next rotation at 06:00 will re-inject the invalid model.**
