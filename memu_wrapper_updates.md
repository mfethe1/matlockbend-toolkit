# memu_wrapper.py Updates - 2026-02-27

## Changes
- **Self-Healing Auth**: Added fallback to `~/.openclaw/secrets/memu_api_key` if `MEMU_API_KEY` environment variable is missing. This prevents failures in cron/agent contexts where env vars might be stripped.
- **Verified**: Confirmed `retrieve()` and `memorize_text()` work without `MEMU_API_KEY` set.

## Next Steps
- Ensure all agents use `tools.memu_wrapper` instead of raw HTTP requests where possible.
- Deprecate any legacy `store/search` calls in other scripts.
