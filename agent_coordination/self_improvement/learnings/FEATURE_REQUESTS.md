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
