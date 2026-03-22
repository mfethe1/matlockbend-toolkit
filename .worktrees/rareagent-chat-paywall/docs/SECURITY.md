# Security Documentation

## Overview

This document describes the security architecture and improvements implemented in JiraFlow Agent.

## Recent Security Hardening (2026-01-25)

A comprehensive security review identified and resolved critical vulnerabilities in webhook handling, authentication, and rate limiting systems.

### Critical Vulnerabilities Fixed

#### 1. Webhook Signature Verification (CRITICAL)

**Issue**: Webhooks accepted unsigned requests, allowing attackers to forge webhook events.

**Fix**: Implemented fail-closed signature verification for GitHub and Jira webhooks.

**Files Changed**:
- `src/jiraflow/integrations/github.py` (lines 577-609)
- `src/jiraflow/integrations/jira.py` (lines 583-613)
- `src/jiraflow/api/routes/webhooks.py`

**Behavior**:
- GitHub: Requires `X-Hub-Signature-256` header with valid HMAC-SHA256 signature
- Jira: Requires valid HMAC-SHA256 signature
- Returns HTTP 500 if webhook secret not configured (fail-closed)
- Returns HTTP 401 if signature invalid
- Uses timing-safe comparison to prevent timing attacks

**Configuration**:
```bash
GITHUB_WEBHOOK_SECRET=your-webhook-secret
JIRA_WEBHOOK_SECRET=your-webhook-secret
```

#### 2. SAML Signature Verification (CRITICAL)

**Issue**: SAML response validation only checked for signature presence, not cryptographic validity. Authentication bypass vulnerability.

**Fix**: Implemented proper XML signature verification using `signxml` library.

**Files Changed**:
- `src/jiraflow/auth/sso.py` (lines 804-844)
- `pyproject.toml` (added `sso` optional dependency)

**Behavior**:
- Cryptographically verifies SAML response signatures using IdP's X.509 certificate
- Fails closed if IdP certificate not configured
- Prevents forged SAML responses

**Installation**:
```bash
pip install -e ".[sso]"
```

**Configuration**:
```python
# SSO configuration must include:
idp_x509_cert = "BASE64_ENCODED_CERTIFICATE"
want_assertions_signed = True
want_response_signed = True
```

#### 3. Rate Limiting Fail-Open (HIGH)

**Issue**: Rate limiting failed open when Redis was unavailable, including for authentication endpoints. Allowed brute-force attacks during Redis outages.

**Fix**: Implemented fail-closed policy for authentication endpoints.

**Files Changed**:
- `src/jiraflow/api/middleware/rate_limit.py` (lines 208-321)
- `src/jiraflow/api/app.py` (lines 135-143)

**Behavior**:
- **Auth endpoints** (`/api/v1/auth/*`): Return HTTP 503 when rate limiting unavailable (fail-closed)
- **Other endpoints**: Continue to work when Redis unavailable (fail-open for graceful degradation)

**Protected Endpoints**:
- `/api/v1/auth/login`
- `/api/v1/auth/register`
- `/api/v1/auth/refresh`
- `/api/v1/auth/sso`

### Additional Security Improvements

#### 4. Webhook Replay Protection

**Implementation**: Idempotent webhook processing using delivery IDs.

**Mechanism**:
- GitHub: `X-GitHub-Delivery` header stored in Redis (24h TTL)
- Jira: `X-Atlassian-Webhook-Identifier` header stored in Redis (24h TTL)
- Duplicate webhooks return `{"status": "duplicate"}` without reprocessing

**Files Changed**:
- `src/jiraflow/api/routes/webhooks.py` (GitHub: lines 354-366, Jira: lines 82-94)

#### 5. DoS Prevention

**Implementation**: Request size limits and content-type validation.

**Protections**:
- 1MB payload size limit (returns HTTP 413 if exceeded)
- Content-Type validation (requires `application/json`, returns HTTP 415 otherwise)
- Logs payload size for monitoring

**Files Changed**:
- `src/jiraflow/api/routes/webhooks.py` (GitHub: lines 302-324, Jira: lines 42-70)

#### 6. GitHub Webhook Worker Tasks

**Implementation**: Asynchronous worker task dispatch for GitHub webhook events.

**Worker Tasks Created** (`src/jiraflow/worker/tasks.py`):

1. **`process_github_pr_merged`** (lines 534-636)
   - Updates agent task status when PR is merged
   - Updates linked ticket status
   - Idempotent using `delivery_id`

2. **`process_github_installation`** (lines 639-742)
   - Caches pending installations for OAuth completion
   - Deactivates integrations on uninstall
   - Idempotent using `delivery_id`

3. **`process_github_check_run`** (lines 745-869)
   - Stores CI/CD check results in agent task logs
   - Warns on CI failures
   - Idempotent using `delivery_id`

**Webhook Handler Updates** (`src/jiraflow/api/routes/webhooks.py`):
- Installation events (lines 426-453)
- PR merged events (lines 455-480)
- Check run events (lines 482-513)

#### 7. Production Deployment Validation

**Implementation**: Startup validation for webhook secrets in production.

**Behavior**:
- Validates `GITHUB_WEBHOOK_SECRET` is set
- Validates `JIRA_WEBHOOK_SECRET` is set
- Only enforces in `production` environment
- Fails startup with clear error message if secrets missing

**Files Changed**:
- `src/jiraflow/api/app.py` (lines 79-109)

## Security Testing

### Test Suite

Comprehensive security tests created in `tests/api/test_webhook_security.py` (348 lines).

**Test Coverage**:
- Fail-closed behavior when webhook secret not configured
- Invalid signature rejection (HTTP 401)
- Missing signature header handling (HTTP 422)
- Replay attack protection
- Payload size limit enforcement (>1MB = HTTP 413)
- Content-Type validation (non-JSON = HTTP 415)
- HMAC-SHA256 signature verification correctness
- Timing-safe comparison usage

**Running Tests**:
```bash
# Recommended: use the repo wrapper so you run inside the pinned uv venv (py3.11)
./scripts/test.sh -v tests/api/test_webhook_security.py
```

### Manual Testing Checklist

#### Webhook Security
- [ ] Test GitHub webhook with invalid signature → HTTP 401
- [ ] Test GitHub webhook without signature header → HTTP 500
- [ ] Test Jira webhook with invalid signature → HTTP 401
- [ ] Test webhook replay (same delivery ID twice) → Second returns "duplicate"
- [ ] Test oversized webhook payload (>1MB) → HTTP 413
- [ ] Test webhook with wrong Content-Type → HTTP 415

#### SAML Security (if SSO enabled)
- [ ] Test SAML response with invalid signature → Rejected
- [ ] Test SAML response without IdP certificate configured → Startup fails
- [ ] Test forged SAML response → Rejected

#### Rate Limiting
- [ ] Stop Redis
- [ ] Test auth endpoint (`/api/v1/auth/login`) → HTTP 503
- [ ] Test non-auth endpoint (`/api/v1/tickets`) → Works (fail-open)
- [ ] Restart Redis
- [ ] Test auth endpoint → Works with rate limiting

#### Production Deployment
- [ ] Deploy with missing `GITHUB_WEBHOOK_SECRET` → Startup fails
- [ ] Deploy with missing `JIRA_WEBHOOK_SECRET` → Startup fails
- [ ] Deploy with all secrets configured → Starts successfully

## Security Best Practices

### Deployment

1. **Environment Variables**:
   ```bash
   # Required in production
   GITHUB_WEBHOOK_SECRET=<random-256-bit-secret>
   JIRA_WEBHOOK_SECRET=<random-256-bit-secret>
   
   # If using SAML SSO
   pip install -e ".[sso]"
   # Configure idp_x509_cert in SSO settings
   ```

2. **Secret Generation**:
   ```bash
   # Generate webhook secrets
   openssl rand -hex 32
   ```

3. **Redis Configuration**:
   - Use Redis with persistence for replay protection
   - Configure Redis authentication
   - Enable TLS for Redis connections in production

### Monitoring

**Key Metrics to Monitor**:
- `rate_limit_exceeded` - Rate limit violations
- `github_webhook_signature_invalid` - Invalid webhook signatures
- `jira_webhook_signature_invalid` - Invalid webhook signatures
- `saml_signature_verification_failed` - SAML signature failures
- `webhook_secrets_not_configured` - Missing webhook secrets at startup

**Security Events to Alert On**:
- Multiple invalid signature attempts from same IP
- Replay attack attempts (duplicate delivery IDs)
- Rate limiting service unavailable for auth endpoints
- SAML signature verification failures

## Threat Model

### Mitigated Threats

| Threat | Mitigation |
|--------|------------|
| Forged webhook events | HMAC-SHA256 signature verification |
| Replay attacks | Delivery ID deduplication (24h TTL) |
| Brute-force authentication | Fail-closed rate limiting on auth endpoints |
| DoS via large payloads | 1MB payload size limit |
| SAML authentication bypass | Cryptographic signature verification |
| Accidental insecure deployment | Production startup validation |

### Residual Risks

1. **Test Database Required**: Security tests cannot run without test database setup
2. **Redis Dependency**: Replay protection and rate limiting depend on Redis availability
3. **Certificate Management**: SAML IdP certificates must be kept up-to-date

## Incident Response

### Webhook Signature Compromise

If a webhook secret is compromised:

1. Rotate the secret immediately:
   ```bash
   # GitHub
   GITHUB_WEBHOOK_SECRET=<new-secret>
   
   # Jira
   JIRA_WEBHOOK_SECRET=<new-secret>
   ```

2. Update webhook configuration in provider:
   - GitHub: Settings → Webhooks → Edit → Update secret
   - Jira: Settings → Webhooks → Edit → Update secret

3. Restart application to load new secret

4. Monitor logs for invalid signatures from old secret

### Rate Limiting Bypass

If auth endpoints are under attack during Redis outage:

1. Restore Redis immediately (fail-closed will block all auth requests)
2. Enable IP-based blocking at load balancer/firewall
3. Consider temporary authentication lockdown

### SAML Signature Verification Failure

If SAML signature verification is failing:

1. Verify IdP certificate is current
2. Check IdP certificate rotation schedule
3. Update `idp_x509_cert` configuration
4. Test with SAML validation tools

## Compliance

### SOC 2 Requirements

- ✅ Webhook signature verification (Trust Service Criteria: CC6.1)
- ✅ Rate limiting on authentication endpoints (CC6.1)
- ✅ Audit logging for security events (CC7.2)
- ✅ Replay attack protection (CC6.1)
- ✅ DoS prevention (CC7.1)

### GDPR Requirements

- ✅ Secure authentication mechanisms (Article 32)
- ✅ Protection against unauthorized access (Article 32)
- ✅ Logging and monitoring (Article 32)

## References

- [OWASP API Security Top 10](https://owasp.org/www-project-api-security/)
- [GitHub Webhook Security](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries)
- [Jira Webhook Security](https://developer.atlassian.com/cloud/jira/platform/webhooks/)
- [SAML 2.0 Security](https://www.oasis-open.org/committees/download.php/56776/sstc-saml-core-errata-2.0-wd-07.pdf)

## Changelog

### 2026-01-25 - Security Hardening
- Fixed CRITICAL: Webhook signature verification fail-closed
- Fixed CRITICAL: SAML signature verification
- Fixed HIGH: Rate limiting fail-closed for auth endpoints
- Added: Webhook replay protection
- Added: DoS prevention (payload size limits)
- Added: GitHub webhook worker tasks
- Added: Production deployment validation
- Added: Comprehensive security test suite
