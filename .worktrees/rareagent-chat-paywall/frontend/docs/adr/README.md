# Architecture Decision Records (ADRs)

This directory contains Architecture Decision Records (ADRs) for the JiraFlow frontend.

## What is an ADR?

An ADR is a document that captures an important architectural decision made along with its context and consequences.

## Why ADRs?

- **Historical context**: Understand why decisions were made
- **Onboarding**: Help new team members understand the codebase
- **Avoid revisiting**: Prevent re-litigating settled decisions
- **Learn from mistakes**: Document what didn't work

## ADR Template

```markdown
# ADR-[NNN]: Title

## Status
[Proposed | Accepted | Deprecated | Superseded by ADR-[NNN]]

## Context
What is the issue that we're seeing that motivates this decision?

## Decision
What is the change that we're proposing and/or doing?

## Consequences
What becomes easier or more difficult because of this change?

## Alternatives Considered
What other options were evaluated?
```

## Index

| ADR | Title | Status | Date |
|-----|-------|--------|------|
| [001](./001-nextjs-app-router.md) | Next.js App Router | Accepted | 2024-01 |
| [002](./002-state-management.md) | State Management Strategy | Accepted | 2024-01 |
| [003](./003-component-library.md) | Component Library Choice | Accepted | 2024-01 |
| [004](./004-api-client-design.md) | API Client Design | Accepted | 2024-01 |
| [005](./005-testing-strategy.md) | Testing Strategy | Accepted | 2024-01 |
| [006](./006-authentication.md) | Authentication Approach | Accepted | 2024-01 |

## Creating a New ADR

1. Copy the template above
2. Number it sequentially (e.g., `007-feature-name.md`)
3. Fill in all sections
4. Submit a PR for review
5. Update this index once accepted
