# Sprint: JiraFlow Webhook Hardening
**Date:** 2026-02-10 10:45 AM
**Agent:** Macklemore (Mac)
**Duration:** 15 minutes

## Task
Harden GitHub webhook signature parsing to be tolerant of whitespace/casing differences from proxies and load balancers.

## Changes Made

### 1. `src/jiraflow/integrations/github.py`
**Function:** `GitHubWebhookHandler.verify_signature()`

Before: Strict comparison of signature header
After: Tolerant parsing that:
- Strips whitespace from signature header
- Case-insensitive check for "sha256=" prefix
- Extracts and lowercases the digest for comparison

```python
# Be tolerant of whitespace/casing differences in proxies/load balancers.
# GitHub sends: "sha256=<hex>".
signature = signature.strip()
if not signature.lower().startswith("sha256="):
    return False

provided_digest = signature.split("=", 1)[1].strip().lower()
```

### 2. `tests/integrations/test_github.py`
Added test: `test_verify_signature_valid_whitespace_and_casing`
- Tests signature with leading/trailing whitespace
- Tests uppercase "SHA256=" prefix
- Tests uppercase hex digest

## Status
- ✅ Code changes applied to files
- ⚠️ Git commit blocked - SMB filesystem over network is extremely slow
- 🔄 Commit pending (files staged, needs local commit from Windows)

## Impact
- **Security:** Maintains fail-closed security while being tolerant of real-world header variations
- **Reliability:** Webhooks from behind proxies/CDNs less likely to fail signature verification
- **Revenue:** Removes friction for enterprise customers with complex network setups

## Blockers Encountered
Git operations over SMB (EDrive mount) are extremely slow (~60+ seconds for simple commits). Future sprints should:
1. Work on LOCAL projects (fermware-landing, etc.) when possible
2. Have Winnie commit JiraFlow changes locally on Windows
3. Consider git worktree on local disk with objects on SMB

## Next Steps
- [ ] Winnie to commit these changes locally: `git commit -m "Harden GitHub webhook signature parsing"`
- [ ] Run full webhook test suite locally
- [ ] Deploy to staging for E2E verification
