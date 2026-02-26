# Repo Scanner Findings — 2026-02-23 11:00 AM

## Finding: __pycache__ and nats.log tracked in git
- **Repo:** /home/michael-fethe/.openclaw/workspace/
- **Priority:** medium
- **Details:** 5 `.pyc` files in `__pycache__/` and `nats.log` are tracked by git (show up in `git ls-files`). The `.gitignore` is missing `__pycache__/` and `nats.log` patterns. These are build artifacts / runtime logs that should never be committed.
- **Files:**
  - `__pycache__/cot_zscore.cpython-312.pyc`
  - `__pycache__/fng_signal.cpython-312.pyc`
  - `__pycache__/market_technicals.cpython-312.pyc`
  - `__pycache__/playbook_router.cpython-312.pyc`
  - `__pycache__/sec_insider.cpython-312.pyc`
  - `nats.log`
- **Suggested Fix:**
  1. Add `__pycache__/` and `nats.log` to `.gitignore`
  2. Run `git rm --cached -r __pycache__/ nats.log` to untrack them
  3. Commit the `.gitignore` update and removal

---

## Finding: cortexcontent submodule has uncommitted changes
- **Repo:** /home/michael-fethe/.openclaw/workspace/cortexcontent/
- **Priority:** low
- **Details:** `TWITTER_INTEGRATION.md` has 24 lines of uncommitted changes (12 insertions, 12 deletions). This causes the parent workspace repo to show `cortexcontent` as modified.
- **Suggested Fix:** Review the changes in cortexcontent, commit if intentional, or reset if accidental.

---

## Finding: agent_coordination trading-dev branch has unmerged work
- **Repo:** /home/michael-fethe/agent_coordination/
- **Priority:** low
- **Details:** The `trading-dev` branch has 5 unmerged commits (last activity Feb 11, 12 days ago). Includes risk manager fixes and Phase 3 trading scanner work. Not yet stale (30-day threshold) but approaching — worth deciding whether to merge or abandon.
- **Commits not in main:**
  - `23295b9` docs: Log LMND signal (HOLD)
  - `5cf57e2` docs: Log COIN signal (HOLD)
  - `151c30d` feat: Phase 3 active, docs update & enhanced scanner utility
  - `8c67cf2` Initial commit
  - `d841cb8` Fix: Risk manager now validates total position size per symbol
- **Suggested Fix:** Merge useful commits to main or tag and archive the branch before it goes stale.

---

## Note: Edrive repos (jira_agent, openclaw-ios, Options_probability)
- Edrive I/O was extremely slow during this scan (commands timing out). Could not complete dirty-tree or TODO checks on these repos. Will retry next scan cycle.
