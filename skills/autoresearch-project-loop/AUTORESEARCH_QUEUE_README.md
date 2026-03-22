# Autoresearch Queue + Ledger

## Purpose
Run reusable repo/website research loops, cap GPU-heavy runs at 2 concurrent jobs, and convert findings into implementation-ready backlog items.

## Core files
- `autoresearch/queue/*.json` — queued/running/done job manifests
- `autoresearch/ledger/experiments.jsonl` — append-only experiment and execution history
- `reports/autoresearch/*.md` — generated reports
- `BACKLOG_AUTO.md` — execution backlog fed by research findings

## Queue states
- `queued`
- `running`
- `blocked`
- `completed`
- `failed`
- `archived`

## Required behavior
1. Intake every target as a manifest.
2. Respect `max_parallel: 2` for GPU-bound jobs.
3. Append every state transition to the ledger.
4. Score candidate findings against a 15-perspective synthetic customer panel that rotates every 21 days.
5. Convert validated findings into backlog items with IDs, owner, evidence, and next action.
6. Feed backlog items into `BACKLOG_AUTO.md` so the team actively works the findings instead of just researching.

## Recommended metrics to track
- Queue metrics: queued count, running count, throughput per week, failure rate, average cycle time
- Research quality: findings per run, validated findings rate, backlog conversion rate, evidence coverage
- Customer-value metrics: weighted satisfaction score, utility value, time to value, trust/confidence, objection severity
- Execution metrics: backlog items shipped, shipped-item validation rate, post-ship panel score delta
