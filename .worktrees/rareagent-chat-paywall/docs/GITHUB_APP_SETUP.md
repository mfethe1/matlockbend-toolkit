# GitHub App Setup Guide

This guide walks you through creating and configuring a GitHub App for JiraFlow Agent integration.

## Prerequisites

- GitHub account with organization admin access (or personal account for testing)
- JiraFlow Agent running locally or deployed (for webhook URL)
- ngrok or similar tunnel for local development

## Step 1: Create a New GitHub App

### Navigate to GitHub App Settings

1. Go to [github.com](https://github.com)
2. Click your profile picture (top-right) → **Settings**
3. Scroll down in the left sidebar → **Developer settings**
4. Click **GitHub Apps** in the left sidebar
5. Click **New GitHub App** button

### Basic Information

| Field | Value |
|-------|-------|
| **GitHub App name** | `jiraflow-agent` (or your custom name - must be unique across GitHub) |
| **Description** | Autonomous Jira-to-PR agent powered by Claude AI |
| **Homepage URL** | Your application URL (e.g., `https://your-domain.com`) |

### Identifying and Authorizing Users

| Field | Value |
|-------|-------|
| **Callback URL** | Leave empty (not used for GitHub Apps) |
| **Setup URL (optional)** | `https://{your-domain}/api/v1/integrations/github/callback` |
| **Redirect on update** | Unchecked |

> **Setup URL vs Callback URL:**
> - **Setup URL** (GitHub Apps): Called when a user installs your app. Used for post-installation setup flow.
> - **Callback URL** (OAuth Apps): Used for OAuth authorization code flow. GitHub Apps don't use this.

### Post Installation

| Field | Value |
|-------|-------|
| **Setup URL (optional)** | `https://{your-domain}/api/v1/integrations/github/callback` |
| **Redirect on update** | Unchecked (recommended) |

### Webhook Configuration

| Field | Value |
|-------|-------|
| **Active** | Checked |
| **Webhook URL** | `https://{your-domain}/api/v1/webhooks/github` |
| **Webhook secret** | Generate with: `openssl rand -hex 32` |

> **Important:** Save the webhook secret - you'll need it for `GITHUB_WEBHOOK_SECRET`.

## Step 2: Configure Permissions

### Repository Permissions

| Permission | Access Level | Purpose |
|------------|--------------|---------|
| **Contents** | Read & Write | Read code, create branches, push commits |
| **Issues** | Read & Write | Read issue details, add comments |
| **Pull requests** | Read & Write | Create PRs, add comments, request reviews |
| **Metadata** | Read-only | (Automatically granted) |

### Organization Permissions

| Permission | Access Level | Purpose |
|------------|--------------|---------|
| **Members** | Read-only | List organization members for assignment |

### Account Permissions

No account permissions required.

## Step 3: Subscribe to Events

Check the following webhook events:

| Event | Purpose |
|-------|---------|
| **Installation** | Notified when app is installed/uninstalled |
| **Pull request** | Track PR status and reviews |
| **Push** | (Optional) Track commits |
| **Issues** | (Optional) Sync issue updates |

## Step 4: Create the App

1. Under "Where can this GitHub App be installed?":
   - Select **Only on this account** for testing
   - Select **Any account** for production
2. Click **Create GitHub App**

## Step 5: Generate Private Key

After creating the app:

1. Scroll down to **Private keys** section
2. Click **Generate a private key**
3. A `.pem` file will download automatically
4. **Store this file securely** - it cannot be downloaded again

## Step 6: Note Your App ID

At the top of your GitHub App settings page, note the **App ID** (a number like `123456`).

## Step 7: Install the App

1. In your GitHub App settings, click **Install App** in the left sidebar
2. Select the organization or account to install on
3. Choose repository access:
   - **All repositories** - Full access to all repos
   - **Only select repositories** - Choose specific repos
4. Click **Install**

## Environment Variables

Add these to your `.env` file:

| Environment Variable | Config Field | Description |
|---------------------|--------------|-------------|
| `GITHUB_APP_ID` | `app_id: int` | GitHub App ID from settings page (e.g., `123456`) |
| `GITHUB_APP_PRIVATE_KEY` | `app_private_key: SecretStr` | PEM key content (NOT file path) - see below |
| `GITHUB_WEBHOOK_SECRET` | `webhook_secret: SecretStr` | Webhook signature secret from Step 1 |

### Setting the Private Key

The `GITHUB_APP_PRIVATE_KEY` expects the **key content**, not a file path.

**Option 1: Inline in .env (escape newlines)**
```bash
GITHUB_APP_PRIVATE_KEY="-----BEGIN RSA PRIVATE KEY-----\nMIIE...\n...\n-----END RSA PRIVATE KEY-----"
```

**Option 2: Multi-line in .env**
```bash
GITHUB_APP_PRIVATE_KEY="-----BEGIN RSA PRIVATE KEY-----
MIIEpAIBAAKCAQEA...
...
-----END RSA PRIVATE KEY-----"
```

**Option 3: Base64 encode (recommended for CI/CD)**
```bash
# Encode
cat private-key.pem | base64 -w 0 > private-key.b64

# In .env
GITHUB_APP_PRIVATE_KEY_B64=LS0tLS1CRUdJTi...
```

> **Note:** The README shows `GITHUB_PRIVATE_KEY_PATH` which is outdated. Use `GITHUB_APP_PRIVATE_KEY` with the key content inline.

### Example .env Configuration

```bash
# GitHub App Integration
GITHUB_APP_ID=123456
GITHUB_APP_PRIVATE_KEY="-----BEGIN RSA PRIVATE KEY-----
MIIEpAIBAAKCAQEA...
(your private key content here)
...
-----END RSA PRIVATE KEY-----"
GITHUB_WEBHOOK_SECRET=a1b2c3d4e5f6...your-webhook-secret...
```

## Verification

### Test Webhook Connectivity

1. Go to your GitHub App settings → **Advanced**
2. Scroll to **Recent Deliveries**
3. After installing the app, you should see a `ping` event
4. Verify it shows a green checkmark (200 response)

### Test API Access

```bash
# Start your JiraFlow server
uvicorn jiraflow.api.app:create_app --factory --reload

# The app should be able to authenticate and list installations
# Check logs for successful GitHub API calls
```

## Troubleshooting

### "Private key is invalid"

- Ensure you're using the key **content**, not a file path
- Check for proper newline handling in your `.env` file
- Verify the key hasn't been truncated

### Webhook not receiving events

- Verify the webhook URL is publicly accessible
- Check the webhook secret matches exactly
- Review **Recent Deliveries** in GitHub App settings for errors

### "Bad credentials" error

- Verify `GITHUB_APP_ID` is correct
- Ensure the private key matches the App ID
- Check the app is installed on the target repository

### Permission denied

- Verify the app has the required permissions
- Check the app is installed on the repository you're accessing
- Ensure you're using an installation token, not the app JWT

## Security Best Practices

1. **Rotate webhook secrets** periodically
2. **Never commit** the private key to version control
3. **Use environment variables** or secrets management (Vault, AWS Secrets Manager)
4. **Limit repository access** to only what's needed
5. **Monitor webhook deliveries** for failed or suspicious requests

## Related Documentation

- [GitHub Apps Documentation](https://docs.github.com/en/apps/creating-github-apps)
- [Authenticating as a GitHub App](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/about-authentication-with-a-github-app)
- [GitHub App Permissions](https://docs.github.com/en/rest/overview/permissions-required-for-github-apps)
