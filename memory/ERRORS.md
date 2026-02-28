# Recurring Error Patterns (2026-02-28)

## 1. MemU API Contract Drift
- **Pattern:** Persistent 404/422/500 errors on `memu` endpoints.
- **Root Cause:** Mismatch between client expectations (legacy `/store/search`, raw text queries) and deployed service (requires embeddings, route changes).
- **Impact:** Context retrieval failure; degraded agent memory.
- **Status:** Active regression.

## 2. Gateway Module Instability
- **Pattern:** `ERR_MODULE_NOT_FOUND` followed by "Self-Heal" gateway restarts.
- **Root Cause:** Post-update module hash drift without clean restart, or corruption in `deps` resolution.
- **Impact:** Service interruption, cron job failures.
- **Status:** Active; triggered "Self-Heal" restart on 2026-02-24.

## 3. Credential Hygiene
- **Pattern:** Hardcoded secrets in documentation (found 2026-02-21).
- **Status:** Remediated, but requires ongoing vigilance.

## 4. Code Safety Flags
- **Pattern:** Skills (`mission-control`, `x-twitter`) flagged for "env harvesting".
- **Status:** Critical warning in `security audit`; requires code review to confirm safety.
