# Session Reviewer Findings — 2026-02-23

## Finding: JiraFlow Outreach Blocked by Expired Credentials
- **Priority:** high
- **Source:** memory/2026-02-22.md (Evening Commit)
- **Evidence:** "JiraFlow outreach Batch 3 remains blocked by expired credentials (JIRAFLOW_API_KEY, RAILWAY_TOKEN)" + revenue scorecard at $0
- **Recurrence:** Mentioned 2/22 evening commit; revenue sprint is the 70% allocation lane and it's producing nothing
- **Action:** Rotate JIRAFLOW_API_KEY and RAILWAY_TOKEN, verify JiraFlow API connectivity, unblock outreach pipeline. This is the #1 revenue blocker.

## Finding: NATS JetStream Ephemeral Storage on Railway
- **Priority:** high
- **Source:** memory/2026-02-23.md (09:12 Railway Deployment)
- **Evidence:** "JetStream store on /tmp is ephemeral (lost on redeploy) — need Railway volume for persistence"
- **Action:** Attach a Railway persistent volume to the NATS service and configure JetStream to use it. Without this, any Railway redeploy wipes all stream/KV state — a silent data loss risk for the Swarm OS control plane.

## Finding: Warden Respawn 409 Name Collision
- **Priority:** medium
- **Source:** memory/2026-02-23.md (09:12 Railway Deployment)
- **Evidence:** "Warden respawn 409 name collision still needs UUID suffix fix"
- **Action:** Update Warden container spawning logic to append a UUID suffix to container names, preventing 409 Conflict errors when respawning containers that share a base name with stopped/dead containers.

## Finding: Rosie Agent Status Persistently Stale
- **Priority:** medium
- **Source:** memory/2026-02-21.md (Evening Commit)
- **Evidence:** "rosie.json is stale (>24h) and marked red; intervention note still present"
- **Recurrence:** Stale Rosie/Winnie status was also flagged on 2/18 memory. This is the 2nd+ occurrence.
- **Action:** Investigate why Rosie's status file isn't being updated. Check if Rosie's cron jobs are running, if the host (harrisons-mac-mini) is reachable, and whether Rosie's gateway is healthy. Consider adding an automated stale-status alert.

## Finding: BuildBid PDF Estimation Wildly Inflated for Large Projects
- **Priority:** medium
- **Source:** memory/2026-02-22.md (10:15 PM Demo E2E Validation)
- **Evidence:** Spring Lake Village PDF estimated at $86M, site plan PDF at $179M — orders of magnitude off. "PDF path returns inflated totals at high quantity scale"
- **Action:** Investigate extraction logic for PDFs — likely interpreting subdivision/lot counts as individual unit quantities. Add quantity sanity-checking bounds and domain-aware scaling in estimate-engine. This affects demo credibility.
