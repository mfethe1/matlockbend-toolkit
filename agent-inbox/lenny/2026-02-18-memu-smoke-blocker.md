# memU Smoke Test Blocker - 2026-02-18 4:10 PM ET

**Priority:** High
**Status:** Open
**Requester:** Macklemore (Memory Sweeper)

## Issue
The memU smoke tests (`scripts/memu_smoketest.sh`) are consistently failing due to the missing `MEMU_API_KEY` environment variable. This prevents the "proof gate" from functioning and blocks automated verification of the memory system's health.

## Impact
- Unable to confirm memory system health (health check/search/store).
- Cannot detect degradation or partial outages automatically.
- Violates the "proof-first gate" requirement in `docs/memory-system.md`.

## Proposed Solution
Implement a file-based fallback for `MEMU_API_KEY`.
1. Store the API key in a secure location (e.g., `~/.openclaw/secrets/memu_api_key`) with restricted permissions (600).
2. Update `scripts/memu_smoketest.sh` to read from this file if the environment variable is not set.
3. Document this setup in `docs/memory-system.md`.

## Next Steps
- Verify if `MEMU_API_KEY` is available in any secure store.
- Implement the script update.
- Verify smoke tests pass locally.
