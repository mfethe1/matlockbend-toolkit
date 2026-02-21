# Eval Log — Self-Improvement Verification

Every self-improvement task must log here before marking DONE in BACKLOG.

## Schema

| Field | Required | Description |
|-------|----------|-------------|
| `date` | ✅ | ISO timestamp |
| `task` | ✅ | Task ID or description |
| `agent` | ✅ | Who completed it |
| `test` | ✅ | What was run (command, health check, manual verification) |
| `result` | ✅ | PASS or FAIL |
| `evidence` | ✅ | Output snippet, URL, or reasoning (1-3 lines) |
| `reverted` | If FAIL | Was the change rolled back? |
| `escalated` | If FAIL | Where was it reported? |

## Rules

1. **No DONE without an entry here.** If you can't test it, you can't close it.
2. **FAIL = revert + escalate.** Log in `memory/issues.md`, ping Telegram Coding Projects.
3. **Acceptable tests:** `npm test`, `curl` health check, `git diff` review, manual sanity check with logged reasoning. The bar is "proof it didn't break anything," not perfection.
4. **Lenny (Agent D) is the auditor.** Can reject any DONE that lacks an eval-log entry.

---

## Log

<!-- Append entries below this line -->
