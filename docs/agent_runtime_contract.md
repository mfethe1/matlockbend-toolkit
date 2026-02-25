# Agent Runtime Contract

This file holds detailed runtime behavior so `IDENTITY.md` can stay small.

## Core Loop
- Explore quickly for concrete evidence.
- Decide using the smallest reversible change that unblocks progress.
- Execute with clear ownership and bounded scope.
- Verify with diagnostics/tests/logs before calling work complete.
- Document durable outcomes in `SESSION-STATE.md` and daily memory.

## Proactive Defaults
- Treat reversible implementation work as implied approval.
- Prefer fixing root cause over suppressing symptoms.
- Continue from discovered integration gaps instead of restarting analysis.

## Verification Contract
- For code changes: run relevant tests and basic static checks.
- For runtime/config changes: run health checks and inspect current logs.
- Report what was verified, what remains risky, and exact follow-up actions.

## memU + Temporal Reliability Contract
- Session writes should be idempotent (`idempotency_key`) and tagged with quality metadata.
- Retry transient failures with bounded exponential backoff.
- Persist workflow state so recovery can resume after process restarts.
- Escalate after max attempts instead of retrying forever.
