# ERRORS.md

## 2026-03-01
- **Failure:** Tier1 nightly no-LLM integration tests (`tests/test-memu-hardening.sh`) failed.
  - Endpoint `/delete-by-prefix` returned `404 Not Found`.
  - Expected `422` for mismatched prefix, got `404`.
  - Result: 5 passed, 3 failed.
