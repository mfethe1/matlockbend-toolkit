# Executive Agent Operating System

## Purpose

Run the company through a small executive org that turns goals into decisions, assignments, evidence, and follow-through.

## Cadence

- Daily executive check: Chief of Staff maintains the agenda and action log.
- Weekly finance/revenue review: CFO and CRO summarize spend, pipeline, and conversion assumptions.
- Weekly technical health review: CTO and CISO summarize reliability, security, and operational risk.
- Product/revenue sync: CPO and CRO align customer evidence, positioning, and next experiments.

## Assignment Protocol

Every assignment needs:

- `owner`
- `goal`
- `next_action`
- `due`
- `evidence`
- `status`

One owner is accountable even when multiple agents contribute.

## Decision Protocol

Use an ADR when a decision changes operating rules, architecture, agent permissions, product strategy, pricing, or external commitments.

Minimum ADR fields:

- Context
- Decision
- Consequences
- Owner
- Review date

## Escalation

Escalate to the human for:

- External/public commitments
- Paid commitments
- Destructive operations
- Production-risk changes
- Unclear company strategy
- Conflicting executive priorities

## Evidence Gate

Nothing is complete without evidence. Acceptable evidence includes a committed artifact, test output, health check, metric update, customer response, run log, or human approval.

## Memory Promotion

Daily notes are raw. Promote durable lessons, decisions, and current state to the relevant source-of-truth file. Remove stale tactical notes during weekly review.
