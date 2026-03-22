# Security Testing Guide

## Overview

This guide provides step-by-step instructions for testing the security improvements implemented in JiraFlow Agent.

## Prerequisites

### Environment Setup

1. **Test Database**:
   ```bash
   # Start PostgreSQL test database
   docker run -d \
     --name jiraflow-test-db \
     -e POSTGRES_USER=test \
     -e POSTGRES_PASSWORD=test \
     -e POSTGRES_DB=test \
     -p 5432:5432 \
     postgres:15
   ```

2. **Redis**:
   ```bash
   # Start Redis
   docker run -d \
     --name jiraflow-redis \
     -p 6379:6379 \
     redis:7
   ```

3. **Environment Variables**:
   ```bash
   # .env.test
   ENVIRONMENT=test
   DATABASE_URL=postgresql://test:test@localhost:5432/test
   REDIS_URL=redis://localhost:6379/0
   
   GITHUB_WEBHOOK_SECRET=test-github-secret-1234567890abcdef
   JIRA_WEBHOOK_SECRET=test-jira-secret-1234567890abcdef
   
   SECRET_KEY=test-secret-key-min-32-chars-long
   JWT_SECRET_KEY=test-jwt-secret-key
   ```

4. **Install Dependencies**:
   ```bash
   pip install -e ".[dev,sso]"
   ```

## Automated Tests

### Running Security Test Suite

```bash
# Run all security tests (recommended - uses uv/py3.11)
./scripts/test.sh -v tests/api/test_webhook_security.py

# Run specific test classes
./scripts/test.sh -v tests/api/test_webhook_security.py::TestGitHubWebhookSecurity
./scripts/test.sh -v tests/api/test_webhook_security.py::TestJiraWebhookSecurity
./scripts/test.sh -v tests/api/test_webhook_security.py::TestWebhookSignatureVerification

# Run with coverage
./scripts/test.sh tests/api/test_webhook_security.py --cov=src/jiraflow --cov-report=html
```

### Expected Test Results

All 18 tests should pass:

```
✓ test_github_webhook_missing_signature_header_fails
✓ test_github_webhook_secret_not_configured_fails_closed
✓ test_github_webhook_invalid_signature_returns_401
✓ test_github_webhook_replay_protection
✓ test_github_webhook_payload_size_limit_1mb
✓ test_github_webhook_invalid_content_type_returns_415
✓ test_jira_webhook_secret_not_configured_fails_closed
✓ test_jira_webhook_invalid_signature_returns_401
✓ test_jira_webhook_replay_protection
✓ test_jira_webhook_payload_size_limit_1mb
✓ test_jira_webhook_invalid_content_type_returns_415
✓ test_github_signature_verification_correct_format
✓ test_github_signature_verification_rejects_wrong_signature
✓ test_github_signature_verification_timing_safe
✓ test_jira_signature_verification_correct_format
✓ test_jira_signature_verification_rejects_wrong_signature
✓ test_webhook_signature_empty_signature_returns_false
✓ test_webhook_signature_no_secret_raises_valueerror
```

## Manual Security Testing

### 1. Webhook Signature Verification

#### Test 1.1: GitHub Webhook with Invalid Signature

```bash
# Generate test payload
PAYLOAD='{"action":"opened","number":1}'
INVALID_SIG="sha256=invalid_signature"

curl -X POST http://localhost:8080/api/v1/webhooks/github \
  -H "Content-Type: application/json" \
  -H "X-GitHub-Event: pull_request" \
  -H "X-GitHub-Delivery: test-delivery-1" \
  -H "X-Hub-Signature-256: $INVALID_SIG" \
  -d "$PAYLOAD"

# Expected: HTTP 401 Unauthorized
```

#### Test 1.2: GitHub Webhook with Missing Signature

```bash
curl -X POST http://localhost:8080/api/v1/webhooks/github \
  -H "Content-Type: application/json" \
  -H "X-GitHub-Event: pull_request" \
  -H "X-GitHub-Delivery: test-delivery-2" \
  -d '{"action":"opened","number":1}'

# Expected: HTTP 422 Unprocessable Entity (missing required header)
```

#### Test 1.3: GitHub Webhook with Valid Signature

```bash
# Generate valid signature
PAYLOAD='{"action":"opened","number":1}'
SECRET="test-github-secret-1234567890abcdef"
SIGNATURE="sha256=$(echo -n "$PAYLOAD" | openssl dgst -sha256 -hmac "$SECRET" | cut -d' ' -f2)"

curl -X POST http://localhost:8080/api/v1/webhooks/github \
  -H "Content-Type: application/json" \
  -H "X-GitHub-Event: pull_request" \
  -H "X-GitHub-Delivery: test-delivery-3" \
  -H "X-Hub-Signature-256: $SIGNATURE" \
  -d "$PAYLOAD"

# Expected: HTTP 200 OK
```

#### Test 1.4: Jira Webhook with Valid Signature

```bash
# Jira uses query parameter for signature
PAYLOAD='{"issue":{"key":"TEST-1"}}'
SECRET="test-jira-secret-1234567890abcdef"

# Calculate signature (Jira uses different format)
SIGNATURE=$(echo -n "$PAYLOAD" | openssl dgst -sha256 -hmac "$SECRET" -binary | base64)

curl -X POST "http://localhost:8080/api/v1/webhooks/jira" \
  -H "Content-Type: application/json" \
  -H "X-Atlassian-Webhook-Identifier: test-webhook-1" \
  -d "$PAYLOAD"

# Expected: HTTP 200 OK (if signature validation passes)
# Note: Actual Jira signature format may vary
```

### 2. Replay Attack Protection

#### Test 2.1: Duplicate Webhook Delivery

```bash
# First request
PAYLOAD='{"action":"opened","number":1}'
SECRET="test-github-secret-1234567890abcdef"
DELIVERY_ID="duplicate-test-123"
SIGNATURE="sha256=$(echo -n "$PAYLOAD" | openssl dgst -sha256 -hmac "$SECRET" | cut -d' ' -f2)"

curl -X POST http://localhost:8080/api/v1/webhooks/github \
  -H "Content-Type: application/json" \
  -H "X-GitHub-Event: pull_request" \
  -H "X-GitHub-Delivery: $DELIVERY_ID" \
  -H "X-Hub-Signature-256: $SIGNATURE" \
  -d "$PAYLOAD"

# Expected: HTTP 200 OK, {"status": "processed"}

# Second request (same delivery ID)
curl -X POST http://localhost:8080/api/v1/webhooks/github \
  -H "Content-Type: application/json" \
  -H "X-GitHub-Event: pull_request" \
  -H "X-GitHub-Delivery: $DELIVERY_ID" \
  -H "X-Hub-Signature-256: $SIGNATURE" \
  -d "$PAYLOAD"

# Expected: HTTP 200 OK, {"status": "duplicate"}
```

### 3. DoS Prevention

#### Test 3.1: Oversized Payload

```bash
# Generate >1MB payload
python3 << 'EOF'
import json
large_payload = {"data": "x" * (1024 * 1024 + 1)}  # >1MB
print(json.dumps(large_payload))
EOF > /tmp/large_payload.json

curl -X POST http://localhost:8080/api/v1/webhooks/github \
  -H "Content-Type: application/json" \
  -H "X-GitHub-Event: pull_request" \
  -H "X-GitHub-Delivery: test-large-payload" \
  -H "X-Hub-Signature-256: sha256=dummy" \
  -d @/tmp/large_payload.json

# Expected: HTTP 413 Request Entity Too Large
```

#### Test 3.2: Invalid Content-Type

```bash
curl -X POST http://localhost:8080/api/v1/webhooks/github \
  -H "Content-Type: text/plain" \
  -H "X-GitHub-Event: pull_request" \
  -H "X-GitHub-Delivery: test-content-type" \
  -H "X-Hub-Signature-256: sha256=dummy" \
  -d "plain text payload"

# Expected: HTTP 415 Unsupported Media Type
```

### 4. Rate Limiting

#### Test 4.1: Rate Limit Fail-Closed (Auth Endpoints)

```bash
# Stop Redis
docker stop jiraflow-redis

# Test auth endpoint
curl -X POST http://localhost:8080/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"test123"}'

# Expected: HTTP 503 Service Unavailable
# Response: "Rate limiting service unavailable. Authentication endpoints are temporarily unavailable."

# Restart Redis
docker start jiraflow-redis
```

#### Test 4.2: Rate Limit Fail-Open (Non-Auth Endpoints)

```bash
# Stop Redis
docker stop jiraflow-redis

# Test non-auth endpoint (with valid auth token)
curl http://localhost:8080/api/v1/tickets \
  -H "Authorization: Bearer $TOKEN"

# Expected: HTTP 200 OK (fails open for graceful degradation)

# Restart Redis
docker start jiraflow-redis
```

### 5. SAML Signature Verification

#### Test 5.1: Valid SAML Response

```bash
# Requires signxml and lxml
pip install signxml lxml

# Test with valid SAML response (requires proper setup)
python3 << 'EOF'
from signxml import XMLSigner
from lxml import etree

# Create test SAML response
saml_response = """<?xml version="1.0"?>
<samlp:Response xmlns:samlp="urn:oasis:names:tc:SAML:2.0:protocol" 
                xmlns:saml="urn:oasis:names:tc:SAML:2.0:assertion"
                ID="_test123" Version="2.0">
  <saml:Assertion ID="_assertion123" Version="2.0">
    <saml:Subject>
      <saml:NameID>user@example.com</saml:NameID>
    </saml:Subject>
  </saml:Assertion>
</samlp:Response>
"""

print(saml_response)
EOF

# Expected: Signature verification passes when IdP cert configured
```

#### Test 5.2: SAML Without IdP Certificate

```bash
# Start app without IdP certificate configured
unset IDP_X509_CERT

# Attempt SAML authentication
curl -X POST http://localhost:8080/api/v1/auth/sso/callback \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "SAMLResponse=base64_encoded_response"

# Expected: HTTP 500 Internal Server Error
# Response: "SAML signature verification required but IdP certificate not configured"
```

### 6. Production Deployment Validation

#### Test 6.1: Missing Webhook Secrets

```bash
# Set environment to production
export ENVIRONMENT=production

# Unset webhook secrets
unset GITHUB_WEBHOOK_SECRET
unset JIRA_WEBHOOK_SECRET

# Start application
uvicorn jiraflow.api.app:app --factory

# Expected: Startup fails with error:
# "Production environment requires webhook secrets to be configured. 
#  Missing: GITHUB_WEBHOOK_SECRET, JIRA_WEBHOOK_SECRET"
```

#### Test 6.2: All Secrets Configured

```bash
# Set environment to production
export ENVIRONMENT=production

# Set webhook secrets
export GITHUB_WEBHOOK_SECRET=production-github-secret
export JIRA_WEBHOOK_SECRET=production-jira-secret

# Start application
uvicorn jiraflow.api.app:app --factory

# Expected: Startup succeeds with log:
# "webhook_secrets_validated github_configured=True jira_configured=True"
```

## Integration Testing

### End-to-End Webhook Flow

#### GitHub PR Merged Flow

1. **Setup**:
   ```bash
   # Configure GitHub webhook in repository settings
   URL: https://your-domain.com/api/v1/webhooks/github
   Secret: your-github-webhook-secret
   Events: Pull requests, Installations, Check runs
   ```

2. **Test PR Merge**:
   - Create a pull request in GitHub
   - Merge the pull request
   - Verify webhook received: Check logs for `github_pr_merged_queued`
   - Verify worker task executed: Check logs for `agent_task_updated_pr_merged`
   - Verify ticket status updated in database

3. **Verify Idempotency**:
   - GitHub may resend webhook (network retry)
   - Second webhook should log: `github_webhook_duplicate`
   - Ticket should not be updated twice

#### Jira Issue Created Flow

1. **Setup**:
   ```bash
   # Configure Jira webhook
   URL: https://your-domain.com/api/v1/webhooks/jira
   Events: Issue created, Issue updated
   ```

2. **Test Issue Creation**:
   - Create issue in Jira
   - Verify webhook received: Check logs for `jira_issue_created`
   - Verify triage task queued: Check logs for `triage_task_queued`
   - Verify ticket created in database

## Security Monitoring

### Log Analysis

Monitor these security events in production:

```bash
# Invalid signatures (potential attack)
grep "signature_invalid" /var/log/jiraflow/app.log

# Replay attempts
grep "webhook_duplicate" /var/log/jiraflow/app.log

# Rate limit violations
grep "rate_limit_exceeded" /var/log/jiraflow/app.log

# DoS attempts
grep "payload_too_large" /var/log/jiraflow/app.log

# SAML failures
grep "saml_signature_verification_failed" /var/log/jiraflow/app.log
```

### Metrics Dashboard

Key metrics to monitor:

| Metric | Alert Threshold | Action |
|--------|----------------|--------|
| `webhook_signature_invalid_total` | >10/hour from same IP | Block IP |
| `webhook_replay_attempts_total` | >5/hour | Investigate |
| `rate_limit_exceeded_total` (auth) | >100/hour | Check for DDoS |
| `saml_signature_failed_total` | >5/hour | Check IdP cert |

## Troubleshooting

### Issue: Webhook signature validation always fails

**Symptoms**: All webhooks return HTTP 401

**Diagnosis**:
```bash
# Check if secret is configured
echo $GITHUB_WEBHOOK_SECRET
echo $JIRA_WEBHOOK_SECRET

# Check application logs
grep "webhook_secret_not_configured" /var/log/jiraflow/app.log
```

**Solution**:
```bash
# Set webhook secrets
export GITHUB_WEBHOOK_SECRET=your-secret
export JIRA_WEBHOOK_SECRET=your-secret

# Restart application
systemctl restart jiraflow
```

### Issue: Rate limiting fails open for auth endpoints

**Symptoms**: Auth endpoints work when Redis is down

**Diagnosis**:
```bash
# Check Redis connectivity
redis-cli ping

# Check rate limit middleware configuration
grep "fail_closed_paths" src/jiraflow/api/app.py
```

**Solution**:
- Verify `RateLimitMiddleware` is mounted with `fail_closed_paths` configured
- Check Redis connection in application logs

### Issue: SAML signature verification fails

**Symptoms**: All SAML logins fail with signature error

**Diagnosis**:
```bash
# Check if signxml is installed
pip list | grep signxml

# Check IdP certificate configuration
echo $IDP_X509_CERT
```

**Solution**:
```bash
# Install SAML dependencies
pip install -e ".[sso]"

# Verify IdP certificate is current
# Update IDP_X509_CERT with latest certificate from IdP
```

## Compliance Testing

### SOC 2 Audit Checklist

- [ ] Webhook signatures verified (CC6.1)
- [ ] Rate limiting active on auth endpoints (CC6.1)
- [ ] Security events logged (CC7.2)
- [ ] Replay attacks prevented (CC6.1)
- [ ] DoS protections active (CC7.1)
- [ ] Production deployment validation (CC6.1)

### Penetration Testing Scenarios

1. **Webhook Forgery**: Attempt to send webhooks without valid signatures
2. **Replay Attacks**: Resend captured webhook payloads
3. **Brute Force**: Attempt rapid authentication during Redis outage
4. **DoS**: Send oversized or malformed webhook payloads
5. **SAML Bypass**: Attempt forged SAML responses

## Continuous Testing

### CI/CD Integration

```yaml
# .github/workflows/security-tests.yml
name: Security Tests

on: [push, pull_request]

jobs:
  security:
    runs-on: ubuntu-latest
    
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_USER: test
          POSTGRES_PASSWORD: test
          POSTGRES_DB: test
        ports:
          - 5432:5432
      
      redis:
        image: redis:7
        ports:
          - 6379:6379
    
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: |
          pip install -e ".[dev,sso]"
      
      - name: Run security tests
        run: |
          pytest tests/api/test_webhook_security.py -v
        env:
          DATABASE_URL: postgresql://test:test@localhost:5432/test
          REDIS_URL: redis://localhost:6379/0
          GITHUB_WEBHOOK_SECRET: test-secret
          JIRA_WEBHOOK_SECRET: test-secret
```

## Next Steps

After completing these tests:

1. Review all security logs for anomalies
2. Update monitoring dashboards with new metrics
3. Document any issues found
4. Schedule regular security testing (quarterly)
5. Update incident response procedures

## References

- [OWASP Testing Guide](https://owasp.org/www-project-web-security-testing-guide/)
- [API Security Testing](https://owasp.org/www-project-api-security/)
- [Webhook Security Best Practices](https://docs.github.com/en/webhooks/using-webhooks/best-practices-for-using-webhooks)
