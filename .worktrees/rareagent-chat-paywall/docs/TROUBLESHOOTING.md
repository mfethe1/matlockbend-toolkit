# JiraFlow Troubleshooting Guide

This guide covers common issues and their solutions when running JiraFlow.

---

## Table of Contents

1. [Installation Issues](#installation-issues)
2. [Connection Errors](#connection-errors)
3. [Authentication Problems](#authentication-problems)
4. [Jira Integration](#jira-integration)
5. [GitHub Integration](#github-integration)
6. [AI Provider Issues](#ai-provider-issues)
7. [Billing & Usage](#billing--usage)
8. [Performance Problems](#performance-problems)
9. [Worker Issues](#worker-issues)
10. [Database Issues](#database-issues)
11. [Getting Help](#getting-help)

---

## Installation Issues

### Python version mismatch

**Error**: `Python 3.11+ required` (or dependency resolver errors on Python 3.14+)

**Solution**:
```bash
# Check your Python version
python3 --version

# This repo currently targets Python 3.11/3.12 (see pyproject.toml: requires-python <3.14)
# Recommended: use uv to create a local venv with a supported Python
./scripts/dev-venv.sh

# Alternative: install Python 3.11/3.12 using pyenv
pyenv install 3.12.7
pyenv local 3.12.7
```

### Missing dependencies

**Error**: `ModuleNotFoundError: No module named 'xxx'`

**Solution**:
```bash
# Reinstall dependencies
pip install -e ".[dev]"

# Or with uv
uv pip install -e ".[dev]"
```

### Database driver issues

**Error**: `No module named 'asyncpg'`

**Solution**:
```bash
pip install asyncpg
# or
pip install "jiraflow[postgres]"
```

---

## Connection Errors

### Cannot connect to database

**Error**: `Connection refused` or `could not connect to server`

**Diagnosis**:
```bash
# Check if PostgreSQL is running
docker ps | grep postgres
systemctl status postgresql

# Test connection
psql -h localhost -U jiraflow -d jiraflow -c "SELECT 1"
```

**Solutions**:

1. **PostgreSQL not running**:
   ```bash
   docker compose up -d postgres
   # or
   systemctl start postgresql
   ```

2. **Wrong connection string**:
   ```bash
   # Check DATABASE_URL in .env
   echo $DATABASE_URL
   
   # Correct format:
   # postgresql+asyncpg://user:password@host:5432/database
   ```

3. **Firewall blocking**:
   ```bash
   # Check if port is open
   nc -zv localhost 5432
   ```

### Cannot connect to Redis

**Error**: `Connection refused` on Redis

**Diagnosis**:
```bash
# Check Redis status
docker ps | grep redis
redis-cli ping
```

**Solutions**:
```bash
# Start Redis
docker compose up -d redis

# Check Redis URL
echo $REDIS_URL
# Format: redis://[:password@]host:6379/0
```

---

## Authentication Problems

### Invalid JWT token

**Error**: `401 Unauthorized - Invalid token`

**Causes & Solutions**:

1. **Token expired**:
   - Tokens expire after `JWT_EXPIRATION_HOURS` (default: 24)
   - Refresh the token via `/auth/refresh`

2. **Wrong secret key**:
   ```bash
   # Ensure JWT_SECRET_KEY matches between services
   echo $JWT_SECRET_KEY
   ```

3. **Token format**:
   ```bash
   # Correct header format:
   Authorization: Bearer <token>
   ```

### SSO login fails

**Error**: `SAML assertion invalid`

**Solutions**:

1. **Clock skew**:
   ```bash
   # Sync server time
   ntpdate -u pool.ntp.org
   ```

2. **Certificate mismatch**:
   - Re-download IdP metadata
   - Update `SAML_METADATA_URL`

3. **ACS URL incorrect**:
   - Ensure callback URL matches IdP configuration
   - Format: `https://api.jiraflow.io/auth/saml/callback`

---

## Jira Integration

### Webhook not triggering

**Error**: Jira events not reaching JiraFlow

**Diagnosis**:
```bash
# Check webhook logs
curl -s https://your-jira.atlassian.net/rest/webhooks/1.0/webhook
```

**Solutions**:

1. **Webhook URL incorrect**:
   - URL should be: `https://api.jiraflow.io/webhooks/jira`
   - Must be HTTPS with valid certificate

2. **IP allowlist**:
   - Add Jira's IPs to your firewall allowlist
   - Atlassian IPs: https://ip-ranges.atlassian.com/

3. **Webhook secret mismatch**:
   ```bash
   echo $JIRA_WEBHOOK_SECRET
   # Must match the secret configured in Jira
   ```

### OAuth token expired

**Error**: `401 - OAuth token invalid or expired`

**Solution**:
```bash
# Refresh tokens are handled automatically
# If persistent, reconnect integration:
# Dashboard → Integrations → Jira → Reconnect
```

### Rate limited by Jira

**Error**: `429 Too Many Requests`

**Solution**:
```bash
# JiraFlow has built-in rate limiting
# Check circuit breaker status:
curl http://localhost:8080/health/circuits

# If Jira circuit is open, wait for reset
```

---

## GitHub Integration

### App installation issues

**Error**: `GitHub App not installed`

**Solutions**:

1. **Install on correct org**:
   - Go to GitHub App settings
   - Click "Install" on target organization

2. **Repository access**:
   - Ensure app has access to required repositories
   - Settings → Installed GitHub Apps → Configure

### PR creation fails

**Error**: `Could not create pull request`

**Causes & Solutions**:

1. **Branch protection**:
   - App may not have bypass permissions
   - Check branch protection rules

2. **Missing permissions**:
   ```yaml
   # Required permissions in app manifest:
   permissions:
     contents: write
     pull_requests: write
   ```

3. **Rate limited**:
   ```bash
   # Check remaining API calls
   curl -H "Authorization: token $GITHUB_TOKEN" \
     https://api.github.com/rate_limit
   ```

---

## AI Provider Issues

### API key invalid

**Error**: `401 - Invalid API key`

**Solution**:
```bash
# Check API key is set correctly
echo $OPENAI_API_KEY | head -c 10  # Should start with sk-

# Regenerate key if needed
# https://platform.openai.com/api-keys
```

### Rate limited by OpenAI

**Error**: `429 - Rate limit exceeded`

**Solutions**:

1. **Upgrade plan**:
   - Free tier has strict limits
   - Consider paid tier for production

2. **Implement retries**:
   - JiraFlow has built-in exponential backoff
   - Check `AI_RETRY_MAX_ATTEMPTS` setting

3. **Use queue**:
   - Requests are queued to avoid bursts
   - Check worker concurrency settings

### Model not available

**Error**: `Model 'gpt-4' not found`

**Solution**:
```bash
# Check available models
curl https://api.openai.com/v1/models \
  -H "Authorization: Bearer $OPENAI_API_KEY"

# Use available model
export AI_MODEL=gpt-3.5-turbo
```

---

## Billing & Usage

### Usage limit exceeded

**Error**: `429 - Usage limit exceeded for tickets`

**Response**:
```json
{
  "error": "usage_limit_exceeded",
  "usage_type": "tickets",
  "current_usage": 500,
  "limit": 500,
  "upgrade_url": "/billing/plans"
}
```

**Solutions**:

1. **Check current usage**:
   ```bash
   curl -H "Authorization: Bearer $TOKEN" \
     https://api.jiraflow.io/billing/usage
   ```

2. **Upgrade plan**:
   - Dashboard → Billing → Upgrade
   - Or use billing API

3. **Wait for reset**:
   - Usage resets on billing cycle
   - Check `current_period_end` in subscription

### Stripe webhook failures

**Error**: `400 - Invalid webhook signature`

**Solution**:
```bash
# Verify webhook secret matches
echo $STRIPE_WEBHOOK_SECRET

# Should match secret in Stripe Dashboard
# Developers → Webhooks → Signing secret
```

### Payment failed

**Error**: `past_due` subscription status

**Solution**:
1. Update payment method in billing portal
2. Retry payment: Dashboard → Billing → Retry Payment
3. Check card expiration and limits

---

## Performance Problems

### Slow API responses

**Diagnosis**:
```bash
# Check P95 latency
curl http://localhost:8080/metrics | grep http_request_duration
```

**Solutions**:

1. **Database slow queries**:
   ```bash
   # Check slow query log
   docker logs postgres 2>&1 | grep "duration:"
   
   # Add indexes if needed
   CREATE INDEX CONCURRENTLY idx_tickets_org ON tickets(organization_id);
   ```

2. **Redis cache miss**:
   ```bash
   # Check cache hit rate
   redis-cli INFO stats | grep keyspace
   ```

3. **Scale horizontally**:
   ```bash
   docker compose up -d --scale api=4
   ```

### High memory usage

**Diagnosis**:
```bash
docker stats jiraflow-api jiraflow-worker
```

**Solutions**:

1. **Reduce concurrency**:
   ```bash
   export WORKER_CONCURRENCY=5  # Default: 10
   ```

2. **Limit batch sizes**:
   ```bash
   export MAX_BATCH_SIZE=50  # Default: 100
   ```

3. **Add memory limits**:
   ```yaml
   # docker-compose.yml
   deploy:
     resources:
       limits:
         memory: 2G
   ```

---

## Worker Issues

### Jobs stuck in queue

**Diagnosis**:
```bash
# Check queue length
redis-cli LLEN arq:queue

# Check failed jobs
redis-cli LLEN arq:queue:failed
```

**Solutions**:

1. **Worker not running**:
   ```bash
   docker logs jiraflow-worker
   docker compose up -d worker
   ```

2. **Jobs failing**:
   ```bash
   # Check failed job details
   redis-cli LRANGE arq:queue:failed 0 10
   ```

3. **Clear stuck jobs**:
   ```bash
   # Move failed jobs back to queue
   redis-cli RPOPLPUSH arq:queue:failed arq:queue
   ```

### Worker crash loop

**Error**: Worker keeps restarting

**Diagnosis**:
```bash
docker logs jiraflow-worker --tail 100
```

**Common causes**:

1. **Out of memory**: Increase memory limit
2. **Database connection**: Check connection pool
3. **Redis connection**: Verify Redis URL

---

## Database Issues

### Migration failed

**Error**: `alembic.util.exc.CommandError`

**Solutions**:

1. **Check migration state**:
   ```bash
   alembic current
   alembic history
   ```

2. **Fix broken migration**:
   ```bash
   # Mark as complete manually (use with caution)
   alembic stamp head
   ```

3. **Revert migration**:
   ```bash
   alembic downgrade -1
   ```

### Connection pool exhausted

**Error**: `TimeoutError: QueuePool limit reached`

**Solutions**:

1. **Increase pool size**:
   ```bash
   export DATABASE_POOL_SIZE=30
   export DATABASE_MAX_OVERFLOW=20
   ```

2. **Close idle connections**:
   ```bash
   export DATABASE_POOL_RECYCLE=300  # 5 minutes
   ```

3. **Check for leaks**:
   ```sql
   SELECT * FROM pg_stat_activity WHERE state = 'idle';
   ```

---

## Getting Help

### Collect diagnostic info

Before contacting support, gather:

```bash
# System info
uname -a
python3 --version
docker --version

# JiraFlow version
curl http://localhost:8080/version

# Health status
curl http://localhost:8080/status

# Recent logs
docker logs jiraflow-api --tail 200 > api_logs.txt
docker logs jiraflow-worker --tail 200 > worker_logs.txt

# Environment (redact secrets!)
env | grep -E "^(JIRA|GITHUB|STRIPE|DATABASE|REDIS)" | sed 's/=.*/=REDACTED/'
```

### Support channels

- **Documentation**: https://docs.jiraflow.io
- **GitHub Issues**: https://github.com/jiraflow/jiraflow/issues
- **Discord**: https://discord.gg/jiraflow
- **Email**: support@jiraflow.io
- **Status Page**: https://status.jiraflow.io

### Emergency contacts

For production emergencies:
- **PagerDuty**: Configured in your team's settings
- **Slack**: #jiraflow-oncall channel
