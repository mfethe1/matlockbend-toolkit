# JiraFlow Staging Onboarding Guide

**Goal:** Verify the end-to-end flow from Sign Up -> Payment -> Jira Connection -> Value (PR Creation).

## 🔗 Links
- **App URL:** [https://frontend-staging-13a7.up.railway.app](https://frontend-staging-13a7.up.railway.app)
- **API URL:** [https://api-staging-5871.up.railway.app](https://api-staging-5871.up.railway.app)

## 🧪 Test Script (The "Happy Path")

### 1. Sign Up
1.  Navigate to the [Sign Up Page](https://frontend-staging-13a7.up.railway.app/signup).
2.  Create a new account with a valid email (e.g., `test+user1@example.com`).
3.  Set a password.

### 2. Payment (Stripe Test Mode)
1.  You will be redirected to the Stripe Checkout page.
2.  Select **"Starter"** ($99/mo) or **"Pro"** ($199/mo).
3.  Use the **Stripe Test Card**:
    -   **Number:** `4242 4242 4242 4242`
    -   **Expiry:** Any future date (e.g., `12/30`)
    -   **CVC:** `123`
    -   **ZIP:** `90210`
4.  Click **Subscribe** (or "Start Trial").
5.  Confirm you are redirected back to the Dashboard (`/dashboard`).

### 3. Connect Jira
1.  On the Dashboard, click **"Settings > Integrations"** (or use the "Connect Jira" card).
2.  Click **"Connect Jira"**.
3.  Authorize with your Atlassian account.
    -   **Permissions Requested:** `read:jira-work`, `write:jira-work`, `read:jira-user`.
    -   Make sure to select the Jira site you want to test with.
4.  **Verify:** You should see "Jira Connected" status on the integrations page.

### 4. Trigger Value Moment (Ticket -> PR)
1.  Go to your Jira Project.
2.  Create a new **Task** or **Bug**.
    -   **Summary:** "Update README with installation steps"
    -   **Description:** "Please add a section on how to install dependencies."
3.  **Wait:** Refresh the ticket after ~30-60 seconds.
4.  **Verify:**
    -   JiraFlow bot should comment: "I'm looking into this..."
    -   Go to the JiraFlow Dashboard (`/dashboard/tickets`) and verify the ticket appears.
    -   A GitHub PR should be created and linked in the ticket (if GitHub is also connected).

## 🐛 Troubleshooting
- **No Redirect after Payment?** Check if the URL is correct (`/dashboard`).
- **Jira Connect Fails?** Ensure you are an Admin on the Jira project.
- **No PR Created?** Check if the bot is installed on the GitHub repo (Settings > Integrations > GitHub).
- **Webhooks failing?** Verify the webhook secret is correctly set in Railway (`BILLING_STRIPE_WEBHOOK_SECRET`).

## 📝 Notes
- This is a **Staging** environment. Data may be wiped.
- Stripe is in **Test Mode** (no real charges).
