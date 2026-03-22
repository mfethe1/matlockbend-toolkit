# JiraFlow Onboarding & Demo Script

## 🎯 Objective
Get a **Stranger** from "Who are you?" to "Wow, my Jira is updating itself!" in < 5 minutes.

## 🔗 Critical Links
- **Live App:** https://jira-flow.railway.app
- **Docs:** https://jira-flow.railway.app/docs (if public)
- **Support:** support@jiraflow.ai (placeholder)

## 🎬 The Demo Script (Happy Path)

### Phase 1: The Setup (2 Minutes)
1.  **Sign Up:**
    - Go to https://jira-flow.railway.app
    - Click "Get Started" / "Sign Up".
    - Enter email/password (or Google Auth if enabled).
    - **Outcome:** User is in the dashboard.

2.  **Payment (The Commitment):**
    - Click "Upgrade to Pro" (or select "Starter Plan" during onboarding).
    - Enter test card details (Use Stripe Test Card: `4242 4242 4242 4242`, any future date, any CVC).
    - **Outcome:** Subscription active. Feature gates unlocked.

3.  **Connect Jira:**
    - Click "Connect Jira".
    - Authorize the JiraFlow App via Atlassian OAuth.
    - Select a **Test Project** (don't mess up production yet!).
    - **Outcome:** Jira connected. Webhooks registered.

### Phase 2: The "Magic Moment" (3 Minutes)
*Show them the value immediately.*

1.  **Create a Ticket (The Input):**
    - Go to the connected Jira Project.
    - Create a ticket: "Implement dark mode toggle".
    - Assign it to yourself (or the user).
    - **Action:** Move it to "In Progress".

2.  **Simulate Work (The Git Commit):**
    - (If GitHub is connected - *Note: Ensure GitHub App is installed*)
    - Create a branch: `feature/JIRA-123-dark-mode`
    - Push a commit: `feat: add toggle component JIRA-123 #comment implemented the switch`
    - **Outcome:** Watch Jira.

3.  **The Result (The "Wow"):**
    - **Jira updates automatically:**
        - Comment added: "Commits detected: feat: add toggle component..."
        - Status moved (if configured).
        - Time logged (if enabled).
    - **Slack/Teams Nudge (Optional):**
        - If the ticket sits for 2 days (simulate by editing creation date or wait), they get a polite nudge.

## 🛠 Troubleshooting
- **OAuth fails?** Check if they are an Admin on the Jira instance.
- **Webhooks not firing?** Verify "Issue Created" and "Issue Updated" events are checked in Jira System Settings.
- **No updates?** Check the `Project Key` matches the commit message (e.g., `PROJ-123`).

## 🎁 Follow-Up
- Send them the "Getting Started Guide" PDF.
- Ask for feedback: "Did it save you 5 minutes today?"
