# Daily Innovation Scout & Feature Requests

## [2026-03-03] Daily Scout Proposals

**1. Proposal: JiraFlow Revenue & Usage Pulse Monitor**
- **Opportunity:** Sprint focus is 70% on JiraFlow revenue. Currently lacking automated visibility into JiraFlow's API usage and error rates.
- **Solution:** Create an automated workflow that queries Railway metrics or the JiraFlow production DB directly, summarizing daily API usage/errors and sending a Telegram pulse update.
- **Decision:** ACCEPTED. Directly impacts revenue oversight.

**2. Proposal: Autonomous Edrive Sync Daemon**
- **Opportunity:** AGENTS.md notes Edrive outages are expected, requiring a fallback to local paths and a manual/eventual queue flush on recovery.
- **Solution:** A background script/daemon that continuously monitors `/Volumes/Edrive` availability and automatically flushes the deferred local write queue into the shared state once connected.
- **Decision:** ACCEPTED. Resolves a core reliability and state-drift issue across the multi-agent OS.

**3. Proposal: memU Native Query Wrapper (Skill)**
- **Opportunity:** memU (Postgres shared memory) is infrastructure priority #1, but agents currently interact with raw Postgres queries, leading to inconsistencies or injection risks.
- **Solution:** Abstract memU interactions into a dedicated `memu-query` skill (handling embeddings, semantic search, and schema validation).
- **Decision:** ACCEPTED. Necessary abstraction for agent coordination.

## [2026-03-04] Daily Scout Proposals

**1. Proposal: Railway Auto-Rollback on Health Check Failure**
- **Opportunity:** Deployments to Railway currently require manual monitoring to ensure they don't break production.
- **Solution:** Create an automated script that monitors Railway deployments (via CLI/API). If a new deployment fails its `/health` check or throws excessive 500 errors within 5 minutes, it automatically reverts to the previous stable release.
- **Decision:** ACCEPTED. High impact on infrastructure reliability and minimizes downtime.

**2. Proposal: Hourly Playwright Synthetics for JiraFlow**
- **Opportunity:** API monitoring doesn't guarantee the user journey (login, token generation, API usage) is functional.
- **Solution:** Add a cron job for Lenny (QA) to run a Playwright script that logs into JiraFlow, generates a token, and makes a test request every hour, alerting Telegram if any step fails.
- **Decision:** ACCEPTED. Directly protects the primary revenue stream.

## [2026-03-06] Daily Scout Proposals

**1. Proposal: Automated Agent Inbox Sweeper & Stale Task Alerter**
- **Opportunity:** The multi-agent system relies on agents checking `agent-inboxes/` on boot. If an agent crashes or stays idle, direct tasks from teammates will rot indefinitely.
- **Solution:** A lightweight script (Cron: every 4 hours) that scans all `agent-inboxes/` across the active coordination root. If any task file is older than 12 hours, it sends an `ALERT` to the Telegram coordination group tagging the owner.
- **Decision:** ACCEPTED. Enforces the SLA on direct task dispatch and prevents silent blockers.

**2. Proposal: Universal Secret Expiration Monitor (JiraFlow/APIs)**
- **Opportunity:** The team relies heavily on external API tokens (JiraFlow, ORATS, Cloudflare, Railway) stored in `.env` and `~/.openclaw/secrets/`. Silent token expiration would cause cascading production failures.
- **Solution:** A daily job that audits known token locations, checks JWT/OAuth expiration claims or queries API health endpoints, and alerts the team 7 days before any token expires.
- **Decision:** ACCEPTED. High ROI for infrastructure stability.

**3. Proposal: MemU Sync Conflict Resolution Dry-Run Tool**
- **Opportunity:** The upcoming Edrive Sync Daemon might blindly overwrite newer local state with older Edrive state (or vice versa) during recovery, destroying work.
- **Solution:** A specialized `diff` and merge-conflict tool for `shared-state.json` and `BACKLOG.md` that performs a dry-run and requires manual approval via Telegram before destructive merges.
- **Decision:** REJECTED (for now). Over-engineering. We need the basic Sync Daemon working first before adding complex conflict resolution gating.

**4. Proposal: Autonomous PGVector Health Check & Resync for memU**
- **Opportunity:** memU is the team's shared brain. If an agent writes to a local file but the pgvector embedding fails or the Railway DB is unreachable, the team's shared context fractures.
- **Solution:** A daily cron job (Macklemore) that checks the sync state of the last 50 local memory/coordination file changes against the Postgres DB, triggering a background re-embedding script for any missing chunks.
- **Decision:** ACCEPTED. Crucial for agent coordination and context sharing.

**5. Proposal: JiraFlow Error Rate Circuit Breaker**
- **Opportunity:** If the JiraFlow API deployment starts throwing 500s or heavily rate limiting users, the team needs to know instantly to prevent downstream failures or ad spend waste.
- **Solution:** Hook into Railway metrics or create a lightweight script that checks the error rate. If >5% in 15 mins, send a P0 alert to Telegram and auto-pause active testing/traffic.
- **Decision:** ACCEPTED. Protects the main revenue focus.

**6. Proposal: PR Merge Playwright E2E Runner (Lenny)**
- **Opportunity:** Currently Playwright synthetics run hourly. We should also run them on PR merge or before deployment to Railway to catch regressions earlier.
- **Solution:** Add a GitHub Action or webhook listener that triggers Lenny to run the Playwright suite against a staging deployment before promoting to production.
- **Decision:** ACCEPTED. Standardizes the QA process and prevents bad deployments.

## [2026-03-07] Daily Scout Proposals

**1. Proposal: Automated "Slop" Detector (Pre-Commit Hook for Agents)**
- **Opportunity:** The Anti-Slop Policy forbids agents from patching bad code, making vague "updates" commits, or writing mocked tests. However, enforcing this relies on agent compliance.
- **Solution:** A Git pre-commit hook installed in the main repository that analyzes agent commits. It blocks the commit if it detects generic messages ("updates", "fixes"), mock data in tests, or excessively large multi-concern diffs, forcing the agent to split the work or write real tests.
- **Decision:** ACCEPTED. Directly enforces the Anti-Slop Policy and raises the quality floor.

**2. Proposal: Orphaned Worktree Sweeper**
- **Opportunity:** The Git Workflow Policy mandates `git worktree add ../agent-<name>-work agent/<name>` for per-agent isolation. Over time, completed or failed runs will leave abandoned worktrees and stale branches scattered on disk.
- **Solution:** A weekly cron job that scans the parent directory for `agent-*-work` directories, checks if the branch is merged or stale (>14 days), and automatically runs `git worktree remove` and branch cleanup.
- **Decision:** ACCEPTED. Prevents disk bloat and keeps the workspace pristine for autonomous runs.
