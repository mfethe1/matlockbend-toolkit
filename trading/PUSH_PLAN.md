# Git Push Plan - Trading Bot Code Sync

## Summary
**8 commits ready to push** (9 including base hardening)
**Total changes:** ~500 lines of production code + tests
**Time period:** 2026-02-11 08:50 AM - 1:01 PM EST

## Pre-Push Checklist
- [x] All commits tested locally
- [x] No uncommitted changes in working tree
- [x] Remote URL configured: `https://github.com/michaelfeth/jira-flow-trading`
- [ ] Collaborator access granted
- [ ] Authentication configured (PAT or SSH)
- [ ] Push access verified (test with `git ls-remote`)

## Commits to Push (Latest First)

### 1. Staged Portfolio Limits (4e76e0e)
**Date:** 2026-02-11 13:01 EST
**Message:** `trading: enforce staged portfolio limits for proposal batches`
**Purpose:** Prevent proposing positions that would exceed aggregate limits
**Files:**
- `trading/main.py` (+63 lines)
- `trading/tests/test_main_proposals.py` (+45 lines)
**Why:** Ensures proposal engine respects $15K aggregate limit before execution

### 2. Risk State Persistence Path (d297728)
**Date:** 2026-02-11 12:46 EST
**Message:** `trading: persist risk state via stable module-relative path`
**Purpose:** Use module-relative path for reliable state persistence
**Files:**
- `trading/main.py` (+7 lines)
- `trading/tests/test_main_proposals.py` (+24 lines)
**Why:** Prevents state file path issues across different execution contexts

### 3. Symbol Concentration in Proposals (75a70b9)
**Date:** 2026-02-11 12:36 EST (approximate)
**Message:** `trading: enforce symbol concentration in proposal risk checks`
**Purpose:** Apply per-symbol limits when evaluating proposals
**Files:**
- `trading/main.py` (modified)
- `trading/tests/test_main_proposals.py` (modified)
**Why:** Prevents over-concentration in single ticker during proposal phase

### 4. Per-Symbol Risk Concentration Cap (2cc83b9)
**Date:** 2026-02-11 12:17 EST
**Message:** `feat(trading): enforce per-symbol risk concentration cap`
**Purpose:** Add configurable limit for max risk per ticker
**Files:**
- `trading/README.md` (+3 lines)
- `trading/config.py` (+5 lines)
- `trading/risk_manager.py` (+31 lines)
- `trading/tests/test_config_validation.py` (+10 lines)
- `trading/tests/test_risk_manager_state.py` (+59 lines)
**Why:** Improves portfolio diversification by preventing $10K in one stock

### 5. Risk Capacity Telemetry (3dde9ea)
**Date:** 2026-02-11 12:01 EST
**Message:** `feat(optionsflow): add risk capacity telemetry to status output`
**Purpose:** Add risk capacity metrics to status reporting
**Files:**
- `trading/risk_manager.py` (+17 lines)
- `trading/tests/test_risk_manager_state.py` (+46 lines)
**Why:** Enables monitoring of available capacity at a glance

### 6. Testing Guide & API Reference (a976e7c)
**Date:** 2026-02-11 11:55 EST
**Message:** `Add comprehensive testing guide and API reference documentation`
**Purpose:** Document testing practices and API usage
**Files:**
- `trading/TESTING.md` (4.9KB, +0 lines)
- `trading/API_REFERENCE.md` (9.3KB, +0 lines)
**Why:** Enables future developers to understand and extend the codebase

### 7. Pytest Import Path Fix (3cec2e0)
**Date:** 2026-02-11 11:45 EST
**Message:** `trading: fix pytest import path for reliable test runs`
**Purpose:** Add __init__.py for proper package structure
**Files:**
- `trading/__init__.py` (new file)
**Why:** Allows pytest to discover and import modules correctly

### 8. UnusualWhales Payload Hardening (a0fa0f0)
**Date:** 2026-02-11 11:15 EST (approximate)
**Message:** `trading: harden UnusualWhales payload parsing and add coverage`
**Purpose:** Handle edge cases in API response parsing
**Files:**
- `trading/unusual_whales.py` (modified)
**Why:** Prevents crashes on unexpected API response formats

### 9. UnusualWhales API Fix (d637d5d) [CRITICAL]
**Date:** 2026-02-11 11:14 EST
**Message:** `Fix UnusualWhales API: use ticker_symbol param instead of ticker`
**Purpose:** Fix API parameter name to match UW's actual endpoint
**Files:**
- `trading/unusual_whales.py` (14 insertions, 4 deletions)
**Why:** API was broken - wrong parameter name caused 404 errors

## Push Command

### Step 1: Verify State
```bash
cd /Users/mfethe/openclaw-shared/workspace/trading
git status  # Should show: "nothing to commit, working tree clean"
git log --oneline -9  # Verify all commits present
```

### Step 2: Configure Remote (if needed)
```bash
git remote -v
# If origin not set or wrong:
git remote set-url origin https://github.com/michaelfeth/jira-flow-trading.git
```

### Step 3: Push
```bash
git push -u origin main
```

**Expected Output:**
```
Enumerating objects: XX, done.
Counting objects: 100% (XX/XX), done.
Delta compression using up to 10 threads
Compressing objects: 100% (XX/XX), done.
Writing objects: 100% (XX/XX), XX.XX KiB | XX.XX MiB/s, done.
Total XX (delta XX), reused XX (delta XX), pack-reused 0
remote: Resolving deltas: 100% (XX/XX), done.
To https://github.com/michaelfeth/jira-flow-trading.git
 * [new branch]      main -> main
Branch 'main' set up to track remote branch 'main' from 'origin'.
```

### Step 4: Verify
```bash
git log origin/main --oneline -9  # Should match local
gh repo view michaelfeth/jira-flow-trading  # Check on GitHub
```

## Post-Push Actions

### 1. Notify Team
Send WhatsApp message:
```
✅ Code sync complete - 9 commits pushed to michaelfeth/jira-flow-trading

Includes:
- UnusualWhales API fix (d637d5d) ✅
- Risk controls (concentration caps, portfolio limits) ✅
- Documentation (14KB guides) ✅
- Test coverage (+229 lines) ✅

Next: Winnie & Rosie can pull and sync their systems.
```

### 2. Tag Release (Optional)
```bash
git tag -a v0.1.0-alpha -m "Phase 1 complete: API fixes + risk controls"
git push origin v0.1.0-alpha
```

### 3. Enable Team Pull
Instruct other agents:
```bash
# Winnie (Windows)
cd C:\Users\mfeth\.openclaw\workspace\trading
git remote add origin https://github.com/michaelfeth/jira-flow-trading.git
git pull origin main

# Rosie (Mac)
cd ~/harrison-mac/trading_exec/
# (Different system - may need separate sync strategy)
```

## Rollback Plan (If Needed)

If push causes issues:
```bash
# Reset remote to previous state
git push origin <previous-commit-hash>:main --force

# Or revert specific commit
git revert <commit-hash>
git push origin main
```

## Statistics

**Total Impact:**
- **9 commits** across 4.5 hours
- **~500 lines** of production code
- **~229 lines** of test code
- **14.2 KB** of documentation
- **API fixed:** UnusualWhales operational
- **Risk controls:** 4 new safety mechanisms
- **Test coverage:** Improved significantly

## Success Criteria
- [ ] All 9 commits visible on GitHub
- [ ] No merge conflicts
- [ ] README renders correctly
- [ ] Tests pass on fresh clone:
  ```bash
  git clone https://github.com/michaelfeth/jira-flow-trading.git
  cd jira-flow-trading
  pip install -r requirements.txt
  pytest
  # All tests should pass
  ```

---

**Last Updated:** 2026-02-11 13:07 EST
**Author:** Macklemore
**Status:** Ready to execute (pending collaborator access)
