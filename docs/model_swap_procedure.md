# Model Swap Procedure (Canary Verified)

1. Update framework config to target the intended provider/model alias.
2. Restart gateway/server.
3. Send a canary message with structured marker, e.g.:
   - `CANARY_MODEL_CHECK: return provider+model metadata only`
4. Validate response metadata:
   - expected provider/model appears
   - no fallback provider present
5. If metadata is wrong:
   - auth likely failed and fallback was used
   - fix auth/config, restart, run canary again

## Quick checks
- `openclaw status`
- `openclaw update status`
- `session_status` tool card for current session model signals
