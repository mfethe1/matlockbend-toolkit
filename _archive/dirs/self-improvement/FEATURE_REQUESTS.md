# FEATURE_REQUESTS.md

## Purpose
Maintain improvement ideas and operational feature requests for the agent team.

## Format
- **Request ID**
- **Title**
- **Owner**
- **Rationale**
- **Priority**
- **Acceptance Criteria**

## Open requests

### FR-001 — Self-Improvement Error Hook
- **Owner**: Lenny
- **Rationale**: Prevent silent failures by auto-capturing command-level errors into `ERRORS.md`.
- **Priority**: P0 (runtime reliability)
- **Acceptance Criteria**:
  - Command wrapper exists and appends timestamped failures with stderr context.
  - Reports route to team-facing channel for user-visible failures.

### FR-002 — Daily Council Automation
- **Owner**: Lenny
- **Rationale**: Make platform health, security, and innovation review repeatable.
- **Priority**: P1
- **Acceptance Criteria**:
  - Three council scripts run in a single orchestrated command.
  - Output archived to `self-improvement/reports/<date>/`.
  - Failing checks produce explicit severity/risk entries.

### FR-003 — Tiered Test Scheduler
- **Owner**: Team
- **Rationale**: Split cheap/expensive tests to control cost while keeping rigor.
- **Priority**: P1
- **Acceptance Criteria**:
  - Tier 1 nightly free, no-LLM integration checks.
  - Tier 2 weekly low-cost LLM tests.
  - Tier 3 weekly messaging/roundtrip E2E checks.
