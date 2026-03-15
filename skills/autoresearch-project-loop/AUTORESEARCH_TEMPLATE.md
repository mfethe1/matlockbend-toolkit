# AUTORESEARCH.md

## Mission
<One paragraph: what this repo should improve over the next 2-4 weeks>

## Guardrails
- Keep changes small and reversible.
- Prefer bug fixes, reliability improvements, and developer velocity wins.
- Do not change billing, auth, or production infra without explicit approval.
- Do not touch secrets or commit credentials.
- Use a branch-based workflow; never promote loop output from `main`.
- Start from a clean worktree so each iteration is attributable and reversible.

## Priority Order
1. Reliability (tests, crashes, regressions)
2. Revenue-critical UX/API bottlenecks
3. Developer speed (tooling, scripts, CI time)
4. Refactors only when they reduce risk right now

## Definition of Done per Iteration
- Exactly one scoped improvement
- Verification command passes
- Clear summary written to `.autoresearch/runs/*.jsonl`
- Risk/rollback note included in the iteration output

## Out of Scope
- Large rewrites
- Multi-day migrations
- Broad architecture changes without a written plan

## Verification Command
<example: npm run test:ci>
