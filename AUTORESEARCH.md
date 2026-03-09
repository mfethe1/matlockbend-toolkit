# AUTORESEARCH.md — OpenClaw Workspace Loop Charter

## Mission
Continuously improve reliability, delivery speed, and revenue-impacting execution across this workspace using small autonomous iterations.

## Guardrails
- Keep each change small, reversible, and testable.
- Prioritize reliability + revenue blockers first.
- Do not modify secrets handling or production credentials.
- Do not make destructive external actions from this loop.

## Priority Order
1. Reliability regressions and broken automations
2. Revenue-path blockers (IssueFlow + active products)
3. Developer velocity improvements (scripts, tooling, CI)
4. Documentation that unblocks agent execution

## Definition of Done per Iteration
- One scoped improvement completed
- Relevant verification command passes
- Result logged in `.autoresearch/runs/*.jsonl`

## Out of Scope
- Large rewrites
- Multi-repo migrations in one iteration
- Irreversible infra changes without explicit approval

## Verification Command (default for this workspace)
python3 -m py_compile skills/autoresearch-project-loop/autoresearch_loop.py
