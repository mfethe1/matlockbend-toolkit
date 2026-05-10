# Sentry — Security / Compliance Agent Inbox

## Lane
Security audits, dependency scanning, secret rotation, compliance checks.

## How to Dispatch
Drop a task here with:
- Scope of audit (repo, service, dependency range)
- Severity threshold (critical/high/medium/low)
- Remediation deadline

## Handoff Protocol
DID / NEXT / NEED format. Findings go to `agent-inboxes/<remediating-agent>/` with severity labels.

## Current Backlog
See BACKLOG.md for `sentry/` prefixed items.
