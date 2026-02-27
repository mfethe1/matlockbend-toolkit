# Open-Memory System: Public Contribution Guide (fumemory)

This repo is intended to be a collaborative, reviewable memory system. We use a strict **commit + PR + review** model.

## What belongs in this repo
- Memory system API/runtime code
- Client adapters (Python/Node/CLI helpers)
- Benchmark + smoke tests
- Operational docs: contract schemas, migration notes, incident playbooks
- Reproducible deployment manifests

## What does **not** belong in repo
- API keys / credentials
- Raw PII dumps from chat logs
- Proprietary non-memory data (business secrets, customer info)
- Unreviewed binary artifacts

## Contributor workflow
1. Fork and clone
2. Create a branch: `feat/<short-summary>` or `fix/<short-summary>`
3. Run tests + smoke checks before changes
4. Open PR with:
   - purpose and threat impact
   - test output
   - rollback plan
5. At least one maintainers review for:
   - auth/permission safety
   - query contract compatibility
   - memory retention and deletion semantics

## Security review required on every PR
- Confirm no credentials in diff (`git diff --check -- . ':(exclude)*.lock'` + grep for `api[_-]?key|secret|token`)
- Confirm input validation for query/store/search endpoints
- Confirm request-id/error-path visibility exists for auditability
- Confirm no unsafe eval/remote code loading introduced
- Confirm rate-limit/error semantics don’t hide auth/permission failures as generic 500s

## Suggested labels
- `risk:low`, `risk:medium`, `risk:high`
- `area:memu`, `area:client`, `area:docs`, `area:security`

## Community review
- Reject anything that breaks established route contracts without migration plan.
- Prefer backward compatibility shims over hard removals.
- Record deprecations in `docs/memory-system.md` and `CHANGELOG`.

## Quick PR acceptance checklist
- [ ] Endpoint contract tested with required fields and examples
- [ ] Smoke proof tuple exists (`status + request_id + payload_hash`) for memU write/search changes
- [ ] Secrets handling documented and code paths use env/secrets manager
- [ ] README updated for any behavior change
- [ ] Documentation and tests updated in same commit
