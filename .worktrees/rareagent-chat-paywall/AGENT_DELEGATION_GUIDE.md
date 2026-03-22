# Agent Delegation Quick Reference
**JiraFlow Agent - Task Assignment Guide**

This document provides ready-to-use prompts for delegating tasks to specialized agents to bring the JiraFlow Agent to production readiness.

---

## 🚨 Critical Path (Week 1-3)

### Task 1: Database Migration System [4 hours]
**Agent**: `expert-code-writer`  
**Priority**: P0 - CRITICAL BLOCKER

```
Initialize the Alembic database migration system for the JiraFlow Agent project.

CONTEXT:
- Python FastAPI project with SQLAlchemy models
- Models defined in src/jiraflow/core/models.py
- PostgreSQL 15+ database
- Currently NO migration system exists

DELIVERABLES:
1. Create alembic.ini with database connection configuration
2. Initialize alembic/ directory structure with env.py and script.py.mako
3. Generate initial migration from existing SQLAlchemy models
4. Create revision script that includes all 7 tables:
   - organizations (id, name, plan, ai_enabled, created_at, updated_at)
   - users (id, email, name, hashed_password, mfa_enabled, created_at)
   - organization_memberships (id, organization_id, user_id, role, created_at)
   - jira_integrations (id, organization_id, cloud_id, access_token, refresh_token, expires_at)
   - github_integrations (id, organization_id, installation_id, repositories)
   - tickets (id, organization_id, jira_ticket_id, title, description, triage_score, triage_result)
   - agent_tasks (id, ticket_id, status, task_type, result, created_at, updated_at)
5. Include foreign key constraints and indexes
6. Test upgrade and downgrade
7. Document migration workflow in docs/DATABASE_MIGRATIONS.md

ACCEPTANCE CRITERIA:
- `alembic upgrade head` successfully creates all tables
- `alembic downgrade base` drops all tables
- All foreign keys and indexes present
- Migration runs on fresh PostgreSQL database
- Documentation includes: how to create new migrations, how to run migrations in production
```

---

### Task 2: Complete Automation Pipeline [2 weeks]
**Agents**: `agentic-systems-architect` (design) + `expert-code-writer` (implementation)  
**Priority**: P0 - CRITICAL

#### Phase 1: Design (for agentic-systems-architect)
```
Design the complete end-to-end automation pipeline for JiraFlow Agent.

CONTEXT:
- Currently, components work in isolation but are not connected
- Jira webhooks received but not processed
- Triage engine works but doesn't trigger agents
- Agent creates code but doesn't create PRs
- Need event-driven architecture with background workers

CURRENT ARCHITECTURE:
- FastAPI backend with SQLAlchemy
- ARQ (async Redis queue) for background jobs
- Autonomous agent using Claude AI (agents/autonomous.py)
- Agent dispatcher (agents/dispatcher.py)
- Webhook handlers (api/routes/webhooks.py)

DESIGN REQUIREMENTS:
1. Event flow from Jira webhook → ticket storage → triage → agent execution → PR creation
2. Background worker task definitions and queue structure
3. Error handling and retry strategy
4. Status tracking and progress updates
5. Integration between webhook handlers, workers, and agent system
6. Database schema for task tracking (already exists: agent_tasks table)

DELIVERABLES:
- Detailed architecture diagram (mermaid format)
- Event flow specification
- Task queue design (which tasks, what data they process)
- Database operations for each step
- Error handling strategy
- API for monitoring/status updates

Return a comprehensive design document that can be handed to expert-code-writer for implementation.
```

#### Phase 2: Implementation (for expert-code-writer)
```
Implement the complete automation pipeline based on the architecture design.

CONTEXT:
[Include the design document from Phase 1]

DELIVERABLES:

1. Webhook Processing (src/jiraflow/api/routes/webhooks.py):
   - Complete jira_webhook handler:
     * Parse issue:created, issue:updated events
     * Store/update ticket in database
     * Queue triage task
   - Complete github_webhook handler:
     * Parse pull_request events
     * Update agent_tasks status when PR created/merged/closed
   - Complete stripe_webhook handler:
     * Parse subscription events
     * Update organization subscription status

2. Worker Task Handlers (src/jiraflow/worker/tasks.py):
   - Implement process_ticket_created(ticket_id):
     * Fetch ticket from database
     * Call triage engine
     * Store triage result
     * If score >= 75, queue agent task
   
   - Implement run_autonomous_agent(task_id):
     * Fetch task and ticket from database
     * Initialize autonomous agent
     * Execute agent with ticket context
     * Store code changes
     * Queue PR creation
   
   - Implement create_pull_request(task_id):
     * Fetch task and results
     * Format PR description with Jira link
     * Create PR via GitHub/GitLab API
     * Update task with PR URL
     * Update Jira ticket with PR link

3. Agent Dispatcher Integration (src/jiraflow/agents/dispatcher.py):
   - Modify dispatch() to queue actual worker tasks
   - Return task ID for tracking
   - Add status polling endpoint

4. Autonomous Agent Updates (src/jiraflow/agents/autonomous.py):
   - Modify run() to return structured results (files changed, PR description)
   - Add PR description generation from changes
   - Improve error handling

5. API Endpoints (src/jiraflow/api/routes/tickets.py):
   - Complete POST /api/v1/tickets/{id}/dispatch
   - Complete POST /api/v1/tickets/{id}/approve (merge PR)
   - Complete POST /api/v1/tickets/{id}/reject (close PR)
   - Add GET /api/v1/tickets/{id}/tasks (list agent runs)

6. Integration Tests:
   - Test full flow: webhook → triage → agent → PR
   - Test error scenarios (API failures, timeouts)
   - Test status updates

ACCEPTANCE CRITERIA:
- Jira webhook creates ticket in database and queues triage
- Triage completes and high-scoring tickets queue agent
- Agent executes and generates code changes
- PR created and linked to Jira ticket
- GitHub PR events update task status
- Full end-to-end test passes
- Error handling prevents partial states
```

---

### Task 3: Billing Integration [5 days]
**Agent**: `expert-code-writer`  
**Priority**: P0 - REVENUE BLOCKER

```
Complete the Stripe billing integration for subscription management.

CONTEXT:
- Stripe SDK already installed
- Models exist (billing/models.py) but not fully utilized
- Service structure exists (billing/service.py) but handlers stubbed
- API routes exist (api/routes/billing.py) but return mock data
- Stripe webhook endpoint exists but handlers are TODO

DELIVERABLES:

1. Complete Billing Service (src/jiraflow/billing/service.py):
   - Implement create_customer(organization_id, email, name)
   - Implement create_subscription(customer_id, price_id, trial_days)
   - Implement update_subscription(subscription_id, new_price_id)
   - Implement cancel_subscription(subscription_id, at_period_end=True)
   - Implement get_usage(organization_id, current_period_only=True)
   - Implement record_usage(organization_id, event_type, quantity=1)

2. Complete Webhook Handlers (src/jiraflow/billing/service.py):
   - _handle_subscription_created(event):
     * Store subscription in organization table
     * Update plan, status, current_period_end
   
   - _handle_subscription_updated(event):
     * Update plan if changed
     * Update status if changed
   
   - _handle_subscription_deleted(event):
     * Update status to 'cancelled'
     * Set plan to 'free'
   
   - _handle_invoice_payment_succeeded(event):
     * Log successful payment
     * Extend current_period_end
   
   - _handle_invoice_payment_failed(event):
     * Update status to 'past_due'
     * Send notification to organization admins
     * Enforce limits (disable AI if overdue)

3. Complete API Routes (src/jiraflow/api/routes/billing.py):
   - GET /api/v1/billing/subscription:
     * Fetch from database
     * Fetch current status from Stripe
     * Return subscription details
   
   - POST /api/v1/billing/subscribe:
     * Create Stripe customer if needed
     * Create Stripe checkout session
     * Return checkout URL
   
   - POST /api/v1/billing/change-plan:
     * Update subscription in Stripe
     * Return updated subscription
   
   - DELETE /api/v1/billing/subscription:
     * Cancel in Stripe (at period end)
     * Update database
   
   - GET /api/v1/billing/usage:
     * Fetch current period usage
     * Return by event type (tickets, agent_runs)
   
   - GET /api/v1/billing/invoices:
     * Fetch from Stripe API
     * Return invoice list

4. Usage Tracking:
   - Add record_usage() calls to:
     * Triage engine (increment 'tickets_analyzed')
     * Agent dispatcher (increment 'agent_runs')
   - Add limit checks before processing:
     * Check organization plan limits
     * Return 429 Too Many Requests if over limit

5. Database Updates:
   - Add fields to organizations table (via migration):
     * stripe_customer_id
     * stripe_subscription_id
     * subscription_status (trialing, active, past_due, cancelled)
     * current_period_end
     * usage_tickets_current_period
     * usage_agents_current_period

6. Testing:
   - Unit tests for billing service methods
   - Webhook event simulation tests
   - Integration tests with Stripe test mode
   - Usage limit enforcement tests

ACCEPTANCE CRITERIA:
- Can create subscription via Stripe checkout
- Webhook events properly update database
- Usage tracking increments on operations
- Plan limits enforced (reject requests when over limit)
- Subscription status accurately reflected
- Invoices fetched from Stripe
- Cancel subscription works (at period end)
```

---

## 🔥 High Priority (Week 4-5)

### Task 4: Multi-Factor Authentication [3 days]
**Agent**: `security-auth-expert`  
**Priority**: P1 - ENTERPRISE REQUIREMENT

```
Complete the MFA (Multi-Factor Authentication) implementation using TOTP.

CONTEXT:
- API endpoints exist but have TODO comments
- TOTP library (pyotp) already in dependencies
- Need to store encrypted MFA secrets
- Need backup codes for recovery

DELIVERABLES:

1. Complete MFA Setup (src/jiraflow/api/routes/auth.py):
   - POST /api/v1/auth/mfa/setup:
     * Generate TOTP secret using pyotp
     * Generate QR code data URI for authenticator apps
     * Generate 10 backup codes
     * Store encrypted secret in user.mfa_secret
     * Store encrypted backup codes in user.mfa_backup_codes
     * Return QR code + backup codes to user
   
   - POST /api/v1/auth/mfa/verify-setup:
     * Verify TOTP code against secret
     * If valid, set user.mfa_enabled = True
     * Return success

2. Update Login Flow (src/jiraflow/api/routes/auth.py):
   - POST /api/v1/auth/login:
     * After password verification, check user.mfa_enabled
     * If true, return {"mfa_required": true, "temp_token": "..."}
     * Don't issue full access token yet
   
   - POST /api/v1/auth/mfa/verify-login:
     * Accept temp_token + TOTP code
     * Verify TOTP code
     * If valid, issue access + refresh tokens
     * Return tokens

3. MFA Management:
   - POST /api/v1/auth/mfa/disable:
     * Require password confirmation
     * Clear mfa_secret, mfa_backup_codes
     * Set mfa_enabled = False
   
   - POST /api/v1/auth/mfa/recover:
     * Accept backup code
     * Verify code is valid and not used
     * Mark code as used
     * Optionally disable MFA
     * Issue access tokens

4. Organization MFA Enforcement:
   - Add organization.require_mfa field
   - On API requests, check if user has MFA enabled
   - If org requires MFA but user doesn't have it, return 403

5. Database Changes (via migration):
   - users.mfa_secret (TEXT, encrypted)
   - users.mfa_enabled (BOOLEAN, default false)
   - users.mfa_backup_codes (JSONB, encrypted array)
   - organizations.require_mfa (BOOLEAN, default false)

6. Testing:
   - TOTP generation and verification tests
   - Backup code tests (single-use, expiration)
   - Login flow with MFA tests
   - Recovery flow tests
   - Organization enforcement tests

ACCEPTANCE CRITERIA:
- User can enable MFA with QR code scan
- Login requires TOTP code when MFA enabled
- Backup codes work for recovery
- Codes are single-use
- Organization can enforce MFA for all members
- MFA can be disabled with password confirmation
```

---

### Task 5: Token Revocation [1 day]
**Agent**: `security-auth-expert`  
**Priority**: P1 - SECURITY GAP

```
Implement JWT token revocation system using Redis blacklist.

CONTEXT:
- Currently logout doesn't revoke tokens
- Logged-out users can use JWT until expiry (15 min access, 7 day refresh)
- Need immediate invalidation
- Redis already configured and available

DELIVERABLES:

1. Add JTI to Tokens (src/jiraflow/auth/jwt.py):
   - Add 'jti' (JWT ID) claim to all tokens (use uuid4)
   - Update create_access_token() and create_refresh_token()

2. Token Blacklist (src/jiraflow/auth/jwt.py):
   - Add check_token_revoked(jti: str) -> bool:
     * Check Redis key: f"revoked_token:{jti}"
     * Return True if exists
   
   - Add revoke_token(jti: str, expires_in: int):
     * Set Redis key with expiration matching token expiry
     * Key expires automatically (no cleanup needed)

3. Token Version (src/jiraflow/core/models.py):
   - Add users.token_version (INTEGER, default 0)
   - On token creation, embed token_version in JWT
   - On validation, check if token_version matches current user.token_version
   - Increment token_version on "logout all" to invalidate all tokens

4. Update Logout Endpoints (src/jiraflow/api/routes/auth.py):
   - POST /api/v1/auth/logout:
     * Extract JTI from access token
     * Extract JTI from refresh token (if provided)
     * Revoke both tokens via blacklist
     * Return success
   
   - POST /api/v1/auth/logout-all:
     * Increment user.token_version in database
     * All old tokens become invalid
     * Return success

5. Add Validation Middleware (src/jiraflow/api/middleware/auth.py):
   - On every authenticated request:
     * Extract JTI from token
     * Check if revoked via check_token_revoked()
     * If revoked, return 401 Unauthorized
     * Check if token_version matches user's current version
     * If mismatch, return 401 Unauthorized

6. Session Management (Bonus):
   - GET /api/v1/auth/sessions:
     * List active sessions (from Redis or database)
     * Show device info, IP, last seen
   
   - DELETE /api/v1/auth/sessions/{jti}:
     * Revoke specific session by JTI

7. Testing:
   - Logout revocation tests
   - Revoked token returns 401
   - Token version increment invalidates old tokens
   - Blacklist expiration tests (keys auto-expire)

ACCEPTANCE CRITERIA:
- Logout immediately invalidates tokens
- Revoked tokens return 401
- "Logout all" invalidates all sessions
- Blacklist keys auto-expire
- No memory leak (expired keys cleaned up)
```

---

### Task 6: GitLab Integration [1 week]
**Agent**: `expert-code-writer`  
**Priority**: P1 - ADVERTISED FEATURE

```
Implement complete GitLab integration (mirror GitHub integration pattern).

CONTEXT:
- GitHub integration fully working (src/jiraflow/integrations/github.py)
- GitLab uses similar OAuth 2.0 and API patterns
- Need to support merge requests (GitLab's PRs)
- Webhook format different from GitHub

DELIVERABLES:

1. GitLab Client (src/jiraflow/integrations/gitlab.py):
   - GitLabClient class with methods:
     * __init__(access_token, gitlab_url="https://gitlab.com")
     * authenticate_oauth(code, redirect_uri) -> tokens
     * refresh_token(refresh_token) -> new_tokens
     * get_user() -> user info
     * list_projects(visibility="private") -> list of repos
     * get_project(project_id) -> project details
     * list_branches(project_id)
     * get_file_content(project_id, file_path, ref="main")
     * create_update_file(project_id, file_path, content, branch, commit_message)
     * create_merge_request(project_id, source_branch, target_branch, title, description)
     * update_merge_request(project_id, mr_iid, title, description)
     * merge_merge_request(project_id, mr_iid)
     * close_merge_request(project_id, mr_iid)
     * verify_webhook_signature(payload, signature, secret)
     * parse_webhook_event(headers, payload) -> event object

2. Database Model (via Alembic migration):
   - Create gitlab_integrations table:
     * id (UUID, primary key)
     * organization_id (UUID, foreign key)
     * access_token (TEXT, encrypted)
     * refresh_token (TEXT, encrypted)
     * expires_at (TIMESTAMP)
     * gitlab_url (TEXT, default "https://gitlab.com")
     * projects (JSONB, array of project IDs)
     * created_at, updated_at

3. API Routes (src/jiraflow/api/routes/integrations.py):
   - POST /api/v1/integrations/gitlab/oauth-url:
     * Generate GitLab OAuth URL
     * Return authorization URL
   
   - POST /api/v1/integrations/gitlab/connect:
     * Accept OAuth code
     * Exchange for tokens
     * Store in gitlab_integrations table
     * Return success
   
   - GET /api/v1/integrations/gitlab/projects:
     * List accessible GitLab projects
     * Return project list
   
   - PUT /api/v1/integrations/gitlab/projects:
     * Update selected projects
     * Store in gitlab_integrations.projects

4. Webhook Handler (src/jiraflow/api/routes/webhooks.py):
   - POST /api/v1/webhooks/gitlab:
     * Verify webhook signature (GitLab uses X-Gitlab-Token)
     * Parse event type from X-Gitlab-Event header
     * Handle events:
       - merge_request:opened -> Update task status
       - merge_request:closed -> Update task status
       - merge_request:merged -> Update task, update Jira
     * Queue appropriate worker tasks

5. Agent Integration (src/jiraflow/agents/autonomous.py):
   - Add GitLab-specific PR creation logic
   - Detect if repo is GitLab vs GitHub
   - Use GitLabClient for MR creation
   - Format MR description with Jira links

6. Worker Task Updates (src/jiraflow/worker/tasks.py):
   - Update create_pull_request() to support GitLab:
     * Detect integration type
     * Use appropriate client (GitHub or GitLab)
     * Create MR/PR accordingly

7. Testing:
   - Unit tests for GitLabClient methods
   - OAuth flow tests
   - Webhook signature verification tests
   - MR creation tests
   - Integration test with actual GitLab (test account)

ACCEPTANCE CRITERIA:
- Can connect GitLab account via OAuth
- Can list accessible projects
- Can create merge requests
- Webhooks properly verified and processed
- Agent can create MRs for GitLab repos
- MR events update task status
- Works with both gitlab.com and self-hosted GitLab
```

---

### Task 7: Slack Integration [4 days]
**Agent**: `expert-code-writer`  
**Priority**: P1 - NOTIFICATION SYSTEM

```
Implement Slack integration for notifications and approvals.

CONTEXT:
- Slack mentioned in features
- Data models exist (models.py) but not used
- Need OAuth app installation
- Need interactive messages for approvals

DELIVERABLES:

1. Slack Client (src/jiraflow/integrations/slack.py):
   - SlackClient class:
     * __init__(bot_token)
     * install_app(code) -> tokens (OAuth)
     * send_message(channel_id, text, blocks=None)
     * send_dm(user_id, text, blocks=None)
     * post_interactive_message(channel_id, text, actions=[])
     * update_message(channel_id, ts, text, blocks=None)
     * get_user_info(user_id)
     * verify_signature(timestamp, signature, body, signing_secret)

2. Database Model (via migration):
   - Create slack_integrations table:
     * id (UUID)
     * organization_id (UUID, FK)
     * team_id (TEXT)
     * team_name (TEXT)
     * bot_token (TEXT, encrypted)
     * notification_channel_id (TEXT)
     * created_at, updated_at

3. API Routes (src/jiraflow/api/routes/integrations.py):
   - GET /api/v1/integrations/slack/install-url:
     * Generate Slack OAuth install URL
     * Return URL
   
   - POST /api/v1/integrations/slack/oauth-callback:
     * Handle OAuth callback
     * Exchange code for tokens
     * Store in slack_integrations table

4. Webhook Handler (src/jiraflow/api/routes/webhooks.py):
   - POST /api/v1/webhooks/slack:
     * Verify signature
     * Handle URL verification challenge
     * Handle interactive message events (button clicks)
     * Handle slash commands (future)

5. Notification Service (src/jiraflow/notifications/slack.py):
   - send_triage_notification(organization_id, ticket):
     * Format message with triage score
     * Send to configured channel
   
   - send_agent_completion_notification(organization_id, task):
     * Format message with PR link
     * Send to channel
   
   - send_approval_request(organization_id, task):
     * Create interactive message with Approve/Reject buttons
     * Send to channel
     * Store message_ts for updates
   
   - handle_approval_action(action, user_id, task_id):
     * Process approve/reject button click
     * Update task status
     * Merge or close PR
     * Update original message

6. Integration with Pipeline:
   - After triage: Send notification if score > 50
   - After agent run: Send completion notification
   - After PR creation: Send approval request (if review required)
   - On PR merge: Send success notification

7. Testing:
   - Slack API client tests
   - OAuth flow tests
   - Message formatting tests
   - Interactive message tests
   - Webhook signature verification tests

ACCEPTANCE CRITERIA:
- Can install Slack app to workspace
- Notifications sent on key events (triage, agent completion)
- Approval buttons work (trigger API calls)
- Button clicks update task and PR
- Messages properly formatted with links
- Webhook events processed correctly
```

---

## ⚠️ Medium Priority (Week 6-8)

### Task 8: Complete E2E Test Suite [1 week]
**Agent**: `testing-expert` or `playwright-mcp-testing-expert`  
**Priority**: P2 - QUALITY ASSURANCE

```
Create comprehensive end-to-end test suite using Playwright.

CONTEXT:
- Playwright already configured (frontend/playwright.config.ts)
- Only 2 basic test files exist
- Need to test critical user journeys
- Backend API running on localhost:8080
- Frontend on localhost:3000

DELIVERABLES:

1. Authentication Tests (frontend/e2e/auth/):
   - register.spec.ts: Complete registration flow
   - login.spec.ts: Login, logout, session persistence
   - sso.spec.ts: Google SSO flow (mock)
   - mfa.spec.ts: MFA setup, login with MFA

2. Dashboard Tests (frontend/e2e/dashboard/):
   - tickets.spec.ts: List tickets, filter, search, sort
   - ticket-detail.spec.ts: View ticket, manual dispatch
   - integrations.spec.ts: Connect Jira, GitHub, GitLab

3. Billing Tests (frontend/e2e/billing/):
   - subscribe.spec.ts: Select plan, Stripe checkout (test mode)
   - usage.spec.ts: View usage, approach limit
   - upgrade.spec.ts: Change plan
   - cancel.spec.ts: Cancel subscription

4. Automation Tests (frontend/e2e/automation/):
   - triage.spec.ts: Manual ticket triage
   - agent-run.spec.ts: Dispatch agent, monitor progress
   - approval.spec.ts: Approve PR, reject PR

5. Test Infrastructure:
   - Test fixtures (authenticated user, test organization)
   - Database seeding (test data)
   - API mocking for external services (Stripe, Jira)
   - Screenshot on failure
   - Video recording for failed tests
   - Parallel execution configuration

6. CI Integration:
   - GitHub Actions workflow for E2E tests
   - Run on PR and nightly
   - Upload test results and artifacts

ACCEPTANCE CRITERIA:
- 95%+ critical path coverage
- All tests pass locally
- Tests run in CI (GitHub Actions)
- Parallel execution completes in <10 minutes
- Clear test reports with screenshots/videos
- Tests isolated (no interdependencies)
```

---

### Task 9: CI/CD Pipeline [3 days]
**Agent**: `gcp-deployment-optimizer` or DevOps specialist  
**Priority**: P2 - DEPLOYMENT AUTOMATION

```
Implement complete CI/CD pipeline for automated testing and deployment.

CONTEXT:
- GitHub repository
- Backend: Python FastAPI with Docker
- Frontend: Next.js with Docker
- Target deployment: Google Cloud Run
- PostgreSQL database, Redis cache

DELIVERABLES:

1. CI Workflow (.github/workflows/ci.yml):
   - Trigger: Pull request to main
   - Jobs:
     a. Backend Checks:
        - Install Python dependencies
        - Run ruff linting
        - Run mypy type checking
        - Run pytest (unit + integration)
        - Generate coverage report
        - Upload coverage to Codecov
     
     b. Frontend Checks:
        - Install npm dependencies
        - Run ESLint
        - Run TypeScript type checking
        - Run Jest unit tests
        - Run Playwright E2E tests
        - Build Next.js production
     
     c. Security Scanning:
        - Run Bandit (Python security)
        - Run npm audit
        - Run Trivy (Docker image scanning)
     
     d. Build:
        - Build backend Docker image
        - Build frontend Docker image
        - Test image runs
   
   - Required status checks for merge

2. Staging Deployment (.github/workflows/deploy-staging.yml):
   - Trigger: Push to main branch
   - Steps:
     a. Build and push Docker images to GCR
     b. Run database migrations on staging DB
     c. Deploy to Cloud Run staging:
        - Backend service
        - Frontend service
     d. Run smoke tests against staging
     e. Notify Slack on success/failure

3. Production Deployment (.github/workflows/deploy-production.yml):
   - Trigger: Git tag (v*.*.*)
   - Steps:
     a. Build production images
     b. Run full test suite
     c. Run database migrations on production
     d. Deploy to Cloud Run production (with rollback)
     e. Run E2E tests against production
     f. Create GitHub release with changelog
     g. Notify Slack

4. Nightly Tests (.github/workflows/nightly.yml):
   - Trigger: Cron schedule (2 AM daily)
   - Run full E2E suite against staging
   - Generate test report
   - Notify on failures

5. Docker Improvements:
   - Optimize Dockerfile (multi-stage build)
   - Reduce image size
   - Run as non-root user
   - Security scanning integration

6. Documentation:
   - docs/CICD.md: Workflow descriptions
   - Deployment runbook
   - Rollback procedures
   - Environment variable guide

ACCEPTANCE CRITERIA:
- CI runs on every PR
- All checks must pass to merge
- Main branch auto-deploys to staging
- Git tags deploy to production
- Failed deployments rollback automatically
- Slack notifications working
- < 10 minute CI runtime
```

---

### Task 10: Security Audit [1 week]
**Agent**: `security-auth-expert`  
**Priority**: P1 - PRODUCTION SECURITY

```
Conduct comprehensive security audit and implement hardening measures.

CONTEXT:
- Enterprise SaaS application handling customer data
- Authentication with JWT, SSO, MFA
- Integrations with Jira, GitHub, GitLab, Stripe
- Needs to meet SOC 2, GDPR standards

DELIVERABLES:

1. Security Audit (2 days):
   - Review authentication implementation:
     * JWT creation, validation, revocation
     * Password hashing (Argon2id)
     * SSO implementation
     * MFA implementation
   
   - Review authorization:
     * Endpoint access controls
     * Organization isolation
     * Role-based permissions
     * API token validation
   
   - Review input validation:
     * Pydantic models
     * SQL injection prevention
     * XSS prevention
     * CSRF protection
   
   - Review encryption:
     * Secrets at rest (database)
     * Secrets in transit (HTTPS)
     * API tokens storage
     * Webhook signatures
   
   - OWASP Top 10 assessment
   - Generate audit report with findings

2. Vulnerability Scanning (1 day):
   - Set up Bandit for Python:
     * Add to CI pipeline
     * Fix all HIGH/CRITICAL findings
   
   - Set up npm audit:
     * Run on frontend dependencies
     * Fix vulnerabilities
   
   - Set up Trivy for Docker:
     * Scan images for CVEs
     * Fix base image vulnerabilities

3. Security Hardening (2 days):
   - Add security headers (src/jiraflow/api/middleware/security.py):
     * Content-Security-Policy
     * Strict-Transport-Security (HSTS)
     * X-Frame-Options: DENY
     * X-Content-Type-Options: nosniff
     * X-XSS-Protection
   
   - Implement rate limiting:
     * Per-user limits (authenticated)
     * Per-IP limits (unauthenticated)
     * Endpoint-specific limits (auth endpoints)
   
   - Add input sanitization:
     * HTML escaping
     * SQL injection prevention (verify parameterized queries)
     * Command injection prevention
   
   - Implement CSRF protection:
     * CSRF tokens for state-changing operations
     * Double-submit cookie pattern

4. Penetration Testing (1 day):
   - Authentication bypass attempts
   - Authorization bypass (access other org's data)
   - Injection attacks (SQL, NoSQL, command)
   - Session hijacking
   - XSS attempts
   - CSRF attempts
   - Document findings and fixes

5. Compliance Documentation (1 day):
   - docs/SECURITY.md:
     * Security architecture
     * Threat model
     * Authentication mechanisms
     * Encryption strategy
     * Incident response plan
     * Security contact
   
   - Compliance checklist:
     * SOC 2 readiness
     * GDPR compliance (data handling, right to deletion)
     * HIPAA considerations (if applicable)

6. Secrets Management:
   - Move secrets from .env to proper secret manager:
     * GCP Secret Manager for production
     * AWS Secrets Manager alternative
     * Document secret rotation procedures

ACCEPTANCE CRITERIA:
- Zero HIGH/CRITICAL vulnerabilities in scans
- All OWASP Top 10 risks mitigated
- Security headers present on all responses
- Rate limiting enforced (test with load testing)
- Penetration tests passed
- Compliance documentation complete
- Security scan integrated into CI
```

---

## 🧹 Cleanup & Optimization (Ongoing)

### Task 11: Remove Aspirational Code [5 days]
**Agent**: `codebase-organizer`  
**Priority**: P3 - CODE QUALITY

```
Audit and clean aspirational/scaffolding code to reduce cognitive load.

CONTEXT:
- ~30,000 LOC of template/aspirational code
- Modules like excellence/, nocode/, security/ (advanced features)
- Many features designed but not implemented
- Creates confusion for developers

DELIVERABLES:

1. Audit Phase (1 day):
   - Scan all modules for:
     * Files with >50% TODO/stub code
     * Empty files (like security/cspm.py)
     * Modules with NotImplementedError
   - Categorize each module:
     * KEEP: Core functionality or near completion
     * ARCHIVE: Future roadmap items
     * REMOVE: Speculative or outdated
   - Generate audit report

2. Roadmap Creation (1 day):
   - Create docs/ROADMAP.md with:
     * Current features (implemented)
     * In progress (partially implemented)
     * Planned features (aspirational code)
     * Future considerations (ideas)
   - Prioritize features (P0-P3)
   - Add effort estimates

3. Code Cleanup (2 days):
   - Create feature/future branch
   - Move aspirational modules to branch:
     * excellence/ (predictive analytics, etc.)
     * nocode/ (workflow engine)
     * security/ advanced features (SIEM, SOAR, etc.)
   - Remove empty files
   - Update imports and references
   - Keep interfaces for extensibility (abstract classes)
   - Ensure all tests still pass

4. Documentation Updates (1 day):
   - Update README.md:
     * Remove unimplemented features
     * Clearly mark beta/alpha features
     * Add "Roadmap" section with link
   - Update ARCHITECTURE.md:
     * Reflect current state
     * Show future architecture vision separately
   - Update feature comparison table (pricing)

ACCEPTANCE CRITERIA:
- Codebase contains only working or actively developed features
- All imports resolve correctly
- All tests pass
- Documentation accurately reflects capabilities
- Roadmap clearly shows planned features
- Future code preserved in feature branch
- Reduced LOC count (target: remove 20K+ lines)
```

---

## 📚 Documentation Improvements

### Task 12: Technical Documentation Suite [3 days]
**Agent**: `knowledge-synthesizer`  
**Priority**: P3 - DEVELOPER EXPERIENCE

```
Create comprehensive technical documentation for the JiraFlow Agent project.

DELIVERABLES:

1. Database Documentation (docs/DATABASE.md):
   - Entity-Relationship diagram (use mermaid):
     * Show all tables and relationships
     * Indicate cardinality (one-to-many, etc.)
     * Show important indexes
   
   - Table descriptions:
     * Purpose of each table
     * Important fields and constraints
     * Indexing strategy
   
   - Backup and restore procedures
   - Performance tuning tips
   - Migration workflow

2. Deployment Runbook (docs/RUNBOOK.md):
   - Pre-deployment checklist
   - Environment setup (staging, production)
   - Database migration procedures
   - Environment variables guide (complete list)
   - Service startup order
   - Health check validation steps
   - Rollback procedures (step-by-step)
   - Common deployment issues and solutions
   - Monitoring checks post-deployment

3. Security Documentation (docs/SECURITY_POLICIES.md):
   - Authentication mechanisms:
     * JWT token flow
     * SSO providers supported
     * MFA implementation
   
   - Authorization model:
     * RBAC structure (roles, permissions)
     * Organization isolation
   
   - Encryption:
     * Data at rest (database encryption)
     * Data in transit (TLS 1.3)
     * Secret storage (Secret Manager)
   
   - Secret management:
     * Where secrets are stored
     * How to rotate secrets
   
   - Vulnerability disclosure policy
   - Compliance standards (SOC 2, GDPR, HIPAA)
   - Incident response plan

4. API Documentation (docs/API_VERSIONING.md):
   - Versioning strategy (URL-based: /api/v1/)
   - Deprecation policy:
     * How deprecations are announced
     * Support timeline (6 months notice)
     * Migration guides
   
   - Breaking change guidelines:
     * What constitutes a breaking change
     * How to introduce breaking changes
     * Version bump strategy

5. Troubleshooting Guide (docs/TROUBLESHOOTING.md):
   - Common errors and solutions:
     * Authentication failures
     * Webhook processing issues
     * Agent execution errors
     * Database connection problems
   
   - Debugging techniques:
     * Log locations
     * How to enable debug logging
     * Using Sentry for error tracking
   
   - Support escalation:
     * When to escalate
     * How to gather diagnostic info
     * Contact information

ACCEPTANCE CRITERIA:
- All documentation in Markdown
- Diagrams use mermaid syntax (renders on GitHub)
- Code examples are tested and work
- All docs linked from main README
- Clear, concise writing
- Searchable structure (good headers)
```

---

## Performance & Scaling

### Task 13: Performance Optimization [1 week]
**Agent**: `expert-code-writer`  
**Priority**: P2 - USER EXPERIENCE

```
Optimize application performance and establish monitoring.

DELIVERABLES:

1. Performance Baseline (1 day):
   - Set up Locust or k6 for load testing
   - Create load test scenarios:
     * GET /api/v1/tickets (list with pagination)
     * POST /api/v1/triage/analyze (AI call)
     * GET /api/v1/dashboard (authenticated)
     * Webhook processing throughput
   
   - Run baseline tests:
     * Concurrent users: 10, 50, 100
     * Record p50, p95, p99 latency
     * Record error rate
     * Record throughput (req/s)
   
   - Document baseline in docs/PERFORMANCE.md

2. Database Optimization (2 days):
   - Add missing indexes via migration:
     * tickets(organization_id, created_at DESC)
     * tickets(jira_ticket_id) UNIQUE
     * agent_tasks(ticket_id, created_at DESC)
     * agent_tasks(status, created_at)
     * users(email) UNIQUE
   
   - Review queries for N+1 problems:
     * Use SQLAlchemy joinedload for relationships
     * Add selectinload where appropriate
   
   - Connection pooling:
     * Configure SQLAlchemy pool size
     * Set pool timeout
     * Add pool pre-ping
   
   - Query optimization:
     * Add EXPLAIN ANALYZE for slow queries
     * Optimize triage query (ticket with integrations)

3. Caching Layer (2 days):
   - Implement Redis caching:
     * User sessions (already done via JWT)
     * Triage results (1 hour TTL)
     * Integration tokens (cache until expiry)
     * Organization settings (15 min TTL)
   
   - Create cache decorator:
     * @cache(key_prefix="triage", ttl=3600)
     * Auto-invalidation on updates
   
   - Add cache middleware for API responses:
     * ETag generation
     * Cache-Control headers
     * 304 Not Modified responses

4. API Optimization (1 day):
   - Pagination:
     * Ensure all list endpoints have pagination
     * Default page size: 50
     * Max page size: 100
   
   - Field selection:
     * Add ?fields=id,title,status query param
     * Return only requested fields
   
   - Response compression:
     * Enable gzip for responses >1KB
     * Add to FastAPI middleware
   
   - Async optimization:
     * Ensure all I/O operations are async
     * Use asyncpg instead of psycopg2
     * Parallel API calls where possible

5. Frontend Optimization (1 day):
   - Next.js optimizations:
     * ISR (Incremental Static Regeneration) for landing pages
     * Dynamic imports for heavy components
     * Image optimization (next/image)
     * Font optimization (next/font)
   
   - Bundle analysis:
     * Run npm run analyze
     * Identify large dependencies
     * Code splitting for routes
   
   - CDN setup:
     * Configure Cloudflare or similar
     * Static asset caching (images, fonts, JS, CSS)
     * Edge caching for API responses

6. Monitoring Setup (1 day):
   - Prometheus metrics:
     * Request count by endpoint
     * Request duration (histogram)
     * Error rate by status code
     * Database query duration
     * Queue depth (ARQ)
     * Worker health
   
   - Grafana dashboards:
     * System overview (CPU, memory, disk)
     * Application metrics (requests, errors, latency)
     * Business metrics (tickets processed, PRs created)
     * Database performance (query time, connections)
   
   - Alerts:
     * p95 latency > 1s
     * Error rate > 1%
     * Queue depth > 1000
     * Database connection pool exhausted

ACCEPTANCE CRITERIA:
- p95 latency < 500ms for all endpoints
- Dashboard load time < 2s
- Can handle 100 concurrent users
- No N+1 queries
- Caching reduces database load by 50%+
- Monitoring dashboards operational
- Alerts configured and tested
```

---

## Quick Start Template

To delegate a task, use this template:

```
I need you to work on [TASK NAME] for the JiraFlow Agent project.

[COPY TASK DESCRIPTION FROM ABOVE]

Project Context:
- Backend: Python 3.11, FastAPI, SQLAlchemy, PostgreSQL
- Frontend: Next.js 14, TypeScript, React, TailwindCSS
- Located at: E:\Projects\jira_agent\

Please:
1. Read the relevant files first
2. Ask clarifying questions if needed
3. Implement the solution following the deliverables
4. Run tests to verify
5. Document any important decisions

Let me know when you're ready to start!
```

---

## Parallel Execution Strategy

To maximize speed, run tasks in parallel tracks:

```
WEEK 1-2:
Track A (expert-code-writer): BLOCKER-001 (Migrations) + BLOCKER-003 (Billing)
Track B (agentic-systems-architect → expert-code-writer): BLOCKER-002 (Pipeline)

WEEK 3-4:
Track A (security-auth-expert): FEATURE-003 (MFA) + FEATURE-004 (Token Revocation)
Track B (expert-code-writer): FEATURE-001 (GitLab)

WEEK 5-6:
Track A (expert-code-writer): FEATURE-002 (Slack)
Track B (testing-expert): TEST-001 (E2E Tests)
Track C (gcp-deployment-optimizer): IMPROVE-004 (CI/CD)

WEEK 7-8:
Track A (security-auth-expert): SECURITY-001 (Security Audit)
Track B (expert-code-writer): IMPROVE-002 (Frontend Dashboard)
Track C (expert-code-writer): PERF-001 (Performance)
```

Use the `agent-orchestrator` to coordinate multiple agents working in parallel.
