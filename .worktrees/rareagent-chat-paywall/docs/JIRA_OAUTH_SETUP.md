# Jira OAuth 2.0 (3LO) Setup Guide

This guide walks you through setting up OAuth 2.0 integration with Jira Cloud for JiraFlow Agent.

## Prerequisites

- Atlassian Cloud account
- Access to [Atlassian Developer Console](https://developer.atlassian.com/console/myapps/)
- **Organization admin access** (see [Troubleshooting](#troubleshooting) if you don't have this)

## Step 1: Create OAuth 2.0 App

1. Navigate to [developer.atlassian.com/console/myapps/](https://developer.atlassian.com/console/myapps/)
2. Click **Create** → **OAuth 2.0 integration**
3. Enter app details:
   - **Name**: `JiraFlow Agent` (or your preferred name)
   - **Description**: Autonomous Jira-to-PR agent
4. Click **Create**

## Step 2: Configure Permissions (Scopes)

1. In your app settings, go to **Permissions**
2. Click **Add** next to **Jira API**
3. Add the following scopes:

| Scope | Purpose |
|-------|---------|
| `read:jira-work` | Read issues, projects, and work data |
| `write:jira-work` | Update issues, add comments, transition status |
| `read:jira-user` | Read user information for assignments |
| `offline_access` | Obtain refresh tokens for long-lived access |

4. Click **Save changes**

## Step 3: Configure Authorization

1. Go to **Authorization** in your app settings
2. Click **Add** next to **OAuth 2.0 (3LO)**
3. Set the **Callback URL**:
   ```
   https://{your-domain}/api/v1/integrations/jira/callback
   ```
   
   **For local development with ngrok:**
   ```
   https://{ngrok-subdomain}.ngrok.io/api/v1/integrations/jira/callback
   ```

4. Click **Save changes**

## Step 4: Get Credentials

1. Go to **Settings** in your app
2. Copy the following values:
   - **Client ID**
   - **Client Secret** (click "Show" to reveal)

## Step 5: Configure Environment Variables

Add the credentials to your `.env` file:

```bash
JIRA_CLIENT_ID=your-client-id-here
JIRA_CLIENT_SECRET=your-client-secret-here
```

### Environment Variable Reference

| Env Var | Description |
|---------|-------------|
| `JIRA_CLIENT_ID` | OAuth Client ID from Atlassian Developer Console |
| `JIRA_CLIENT_SECRET` | OAuth Client Secret from Atlassian Developer Console |

## Step 6: Verify Setup

1. Start the JiraFlow Agent server
2. Navigate to the integrations page
3. Click "Connect Jira"
4. You should be redirected to Atlassian's authorization page
5. Grant the requested permissions
6. You'll be redirected back to JiraFlow with a success message

## OAuth Flow Overview

```
┌─────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   User      │     │   JiraFlow      │     │   Atlassian     │
│   Browser   │     │   Agent         │     │   Auth Server   │
└──────┬──────┘     └────────┬────────┘     └────────┬────────┘
       │                     │                       │
       │  1. Click Connect   │                       │
       │────────────────────>│                       │
       │                     │                       │
       │  2. Redirect to     │                       │
       │<────────────────────│                       │
       │     auth URL        │                       │
       │                     │                       │
       │  3. User authorizes │                       │
       │─────────────────────────────────────────────>
       │                     │                       │
       │  4. Redirect with   │                       │
       │<─────────────────────────────────────────────
       │     auth code       │                       │
       │                     │                       │
       │  5. Send code       │                       │
       │────────────────────>│                       │
       │                     │  6. Exchange code     │
       │                     │  for tokens           │
       │                     │──────────────────────>│
       │                     │                       │
       │                     │  7. Access + Refresh  │
       │                     │<──────────────────────│
       │                     │     tokens            │
       │  8. Success         │                       │
       │<────────────────────│                       │
       │                     │                       │
```

## Troubleshooting

### "You don't have permission to create apps"

**Cause**: You need Atlassian organization admin access to create OAuth apps.

**Solutions**:

1. **Request admin access**: Contact your Atlassian organization administrator to:
   - Grant you admin access, OR
   - Create the OAuth app on your behalf

2. **Use a personal Atlassian account**: 
   - Create a free Atlassian Cloud account at [atlassian.com](https://www.atlassian.com/)
   - Create a test Jira project for development
   - You'll have full admin access to your own organization

3. **Request app creation by admin**:
   - Provide your admin with this guide
   - Ask them to share the Client ID and Client Secret with you securely

### "Invalid redirect URI"

**Cause**: The callback URL in your app doesn't match the one used during authorization.

**Solutions**:

1. Ensure the callback URL in Atlassian Developer Console exactly matches your server's URL
2. For local development, update the callback URL each time your ngrok URL changes
3. Consider using a stable ngrok subdomain (requires paid ngrok plan)

### "Scope not authorized"

**Cause**: The requested scopes weren't added to the app permissions.

**Solution**: Go back to Step 2 and ensure all four scopes are added and saved.

### "Token expired"

**Cause**: Access tokens expire after a short period.

**Solution**: JiraFlow automatically refreshes tokens using the `offline_access` scope. If issues persist:
1. Disconnect and reconnect the Jira integration
2. Ensure `offline_access` scope is configured

### "API rate limit exceeded"

**Cause**: Too many API requests in a short period.

**Solution**: JiraFlow includes built-in rate limiting. If you hit limits:
1. Check `JIRA_RATE_LIMIT_REQUESTS_PER_SECOND` in your config (default: 10)
2. Reduce concurrent operations

## Security Best Practices

1. **Never commit credentials**: Add `.env` to `.gitignore`
2. **Rotate secrets periodically**: Regenerate Client Secret in Atlassian Developer Console
3. **Use HTTPS**: Always use HTTPS callback URLs in production
4. **Limit scopes**: Only request scopes your application needs
5. **Monitor access**: Review connected apps in your Atlassian account settings

## Additional Resources

- [Atlassian OAuth 2.0 (3LO) Documentation](https://developer.atlassian.com/cloud/jira/platform/oauth-2-3lo-apps/)
- [Jira REST API Reference](https://developer.atlassian.com/cloud/jira/platform/rest/v3/intro/)
- [Atlassian Developer Console](https://developer.atlassian.com/console/myapps/)
