# ADR-0001: Executive Agent Organization

Date: 2026-05-03

## Context

The existing identity and memory system had strong individual agent files, but company-level execution was too flat. Agent memory existed for `main`, while workflow agents had missing memory directories. The company needs a clearer operating layer that can route strategy, execution, product, revenue, finance, security, and intelligence work.

## Decision

Create an eight-role executive agent organization:

- Chief of Staff
- COO
- CTO
- CPO
- CRO
- CFO
- CISO
- Head of Intel

Each executive agent gets an isolated OpenClaw workspace, local identity, local memory, and a pointer to the shared company memory tree at `/Users/mfethe/openclaw-shared/workspace/company/`.

## Consequences

- Work can be routed by executive function instead of by generic agent identity.
- Company state has durable files for decisions, assignments, metrics, risks, finance, customers, and product contexts.
- Conservative memory activation starts with `main` and `chief-of-staff` before broad rollout.
- Existing four-agent team identity remains untouched while the executive org is added alongside it.

## Owner

Chief of Staff.

## Review Date

2026-05-10.
