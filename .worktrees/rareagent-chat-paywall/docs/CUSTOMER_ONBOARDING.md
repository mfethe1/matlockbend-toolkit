# Getting Started with JiraFlow

Welcome to JiraFlow! This guide will help you set up your autonomous development agent in minutes.

## Overview

JiraFlow connects your Jira issue tracker with your code repositories (GitHub/GitLab) to autonomously solve bugs and implement features.

**What you'll need:**
- Admin access to your **Jira Cloud** project
- Admin access to your **GitHub Organization** (for installing the app)
- ~5 minutes for setup

---

## Step 1: Create your Account

1. Go to [https://app.jiraflow.ai/signup](https://app.jiraflow.ai/signup) (replace with your staging URL if testing).
2. Sign up with your email or Google account.
3. Create your organization workspace.

## Step 2: Connect Jira

JiraFlow needs access to read your tickets and update their status.

1. In the JiraFlow dashboard, go to **Integrations** → **Jira**.
2. Click **Connect Jira**.
3. You will be redirected to Atlassian. Select the Jira site you want to connect.
4. Click **Accept** to grant permissions.
   - *Note: We only request access to read issues, write comments/status updates, and view users.*

## Step 3: Connect GitHub

To write code and create Pull Requests, JiraFlow needs GitHub access.

1. Go to **Integrations** → **GitHub**.
2. Click **Install GitHub App**.
3. You will be redirected to GitHub. Select the organization or personal account where your repositories live.
4. Choose **All repositories** or **Select repositories** to limit access.
5. Click **Install**.

## Step 4: Configure Webhooks

For real-time responsiveness, configure Jira to notify JiraFlow when issues are created.

1. In Jira, go to **System** → **Webhooks**.
2. Click **Create a Webhook**.
3. **Name**: `JiraFlow Agent`
4. **URL**: Copy the Webhook URL from your JiraFlow Dashboard (under Integrations > Jira).
   - Format: `https://api.jiraflow.ai/webhooks/jira?organization_id=YOUR_ID`
5. **Events**: Check the following under "Issue":
   - [x] created
   - [x] updated
   - [x] deleted
6. Scroll down and click **Create**.

## Step 5: Run Your First Test

Let's verify everything is working.

1. Create a new issue in your Jira project.
   - **Summary**: `Fix typo in README`
   - **Description**: `Please change "teh" to "the" in the first paragraph of README.md.`
   - **Label**: Add label `ai-triage` (or your configured trigger label).
2. Wait ~30 seconds.
3. Check the Jira issue comments. You should see:
   - "JiraFlow is analyzing this issue..."
   - A triage report assessing the complexity.
   - (If enabled) A link to a generated Pull Request fixing the typo.

## Troubleshooting

### "I don't see my Jira project"
Ensure you selected the correct "Site" during the Atlassian authorization step. If you have multiple Jira sites, you may need to reconnect.

### "GitHub repositories not listing"
Verify that the GitHub App was installed on the correct organization. You can check this in GitHub Settings > Applications > Installed GitHub Apps.

### "No response on Jira ticket"
1. Check that the Webhook URL in Jira matches exactly what is shown in your JiraFlow dashboard.
2. Ensure the issue matches your trigger criteria (e.g., specific label or project).

---

## Support

Need help? Contact us at support@jiraflow.ai or join our [Slack Community](#).
