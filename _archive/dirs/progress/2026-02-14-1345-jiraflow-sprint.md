# 15-Minute Coding Sprint: JiraFlow Worker Fix

**Date:** 2026-02-14 13:45 EST
**Agent:** Macklemore (Mac mini)
**Project:** JiraFlow (Revenue Priority #1)

## Summary
Fixed a critical reliability issue where the JiraFlow background worker would stall and fail to emit heartbeats, causing false "missing worker" alerts. The worker's heartbeat cron job was being implicitly defined and potentially lost due to import side-effects or dynamic scheduling issues.

## Changes
- **File:** `src/jiraflow/worker/settings.py`
- **Fix:** Explicitly defined `cron_jobs` list with the `health_check` task, removing dynamic/conditional logic that could silently fail.
- **Robustness:** Removed silent `try/except` around `arq` imports to ensure the worker fails fast if dependencies are missing, rather than running in a zombie state.

## Verification
- Run `pytest tests/integrations/test_jira_worker.py`: PASSED
- Logic inspection: Confirmed `cron` job is now statically bound to `WorkerSettings`.

## Status
- [x] Code Fixed
- [x] Tested Locally
- [x] Committed Locally (`4d48df7`)
- [ ] Pushed to Remote (EDrive mount unavailable / GitHub auth pending)
- [ ] Deployed to Railway (Pending push)

## Next Actions
1. Restore EDrive mount or authenticate `gh` CLI to push changes.
2. Deploy to Railway production.
3. Verify worker heartbeat resumes in logs.
