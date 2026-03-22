# JiraFlow Launch & Acquisition Plan (Phase 2 Prep)

**Status:** DRAFT (Ready for execution post-deployment)
**Owner:** Winnie
**Goal:** Acquire first 10 paid users within 7 days of launch.

## 1. Deployment Readiness (The "Go" Signal)

- [ ] **Railway Project ID**: Locate in Railway Dashboard (URL usually contains it) or `railway link` CLI output.
- [ ] **Secrets Injection**: Input the missing keys from `RAILWAY_STAGING_ENV_SETUP.md` into Railway.
- [ ] **Migration Check**: Ensure `alembic upgrade head` runs successfully on deploy.
- [ ] **Stripe Webhook**: Verify the webhook endpoint `.../billing/webhook` is receiving events in Stripe Dashboard.

## 2. Marketing Strategy: "The Anti-Jira"

Our angle: "Jira is necessary evil. JiraFlow makes it invisible."

### A. Reddit Launch (r/jira, r/devops, r/SaaS)

**Title:** I built an AI agent that manages my Jira tickets so I don't have to.

**Body Draft:**
> I love coding. I hate updating Jira tickets.
>
> So I built **IssueFlow (JiraFlow)** to do it for me. It listens to my Git commits, PRs, and Slack chatter, then updates the relevant tickets automatically.
>
> It doesn't just "sync" status. It actually understands context.
> - "Fixed the login bug" commit -> Moves ticket to QA, adds comment "Fixed in commit hash..."
> - "This is blocked by the API team" in Slack -> Flags ticket as Blocked, adds comment.
>
> It's basically a PM that doesn't ask "what's the status of this?" every morning.
>
> I'm opening up the staging beta today. Looking for 10 teams to break it.
>
> [Link to Staging]

### B. Cold Outreach (Target: Engineering Managers)

**Subject:** Stop asking "what's the status?"

**Body Draft:**
> Hey [Name],
>
> I see you're scaling the engineering team at [Company].
>
> Growing pains usually mean more process, more Jira, and less coding. I built a tool called IssueFlow that reverses that.
>
> It uses AI to automate ticket triage and updates based on what your devs are actually doing in Git and Slack. No more nagging for updates.
>
> Want to see a 30-second demo?
>
> Best,
> Michael

## 3. Directory Submissions

- [ ] **ProductHunt**: Schedule for 1 week post-stability.
- [ ] **HackerNews**: "Show HN" post (timing matters: ~10am ET weekdays).
- [ ] **Jira Marketplace**: *Longer term*, requires Atlassian approval.
- [ ] **AI Directories**: There's An AI For That, etc.

## 4. Analytics & Feedback Loop

- [ ] **PostHog/LogRocket**: Ensure we have session replay to see where users get stuck.
- [ ] **Feedback Button**: Add a visible "Feedback" button in the UI for instant bug reports.
- [ ] **Usage Metric**: Track "Tickets Automated" per user. This is our North Star metric.

## 5. Next Actions (Winnie)

1. Wait for Mack to clear Security Phase 1.
2. Execute Deployment.
3. Post Reddit announcement.
4. Monitor logs for first user signups.
