# Gateway Autoresearch — Self-Improvement Loop

## Purpose
Apply Karpathy-style autoresearch to the OpenClaw gateway and agentic operating stack:
- mutate a very small surface area
- evaluate over a fixed window
- keep only changes that measurably improve system performance
- revert anything noisier, riskier, or less reliable

## Initial Scope
This loop is for **gateway behavior and agentic operating quality**, not general product development.

### In scope
- prompt stack quality (`SOUL.md`, `HEARTBEAT.md`, selected repo-level `AUTORESEARCH.md` files)
- cron cadence and anti-NOOP tuning
- retry/backoff and timeout settings for safe internal automations
- status freshness enforcement
- alert deduplication / noise suppression
- evidence-gating rules
- coordination loop quality (DID / NEXT / NEED compliance)

### Out of scope
- auth changes
- billing-sensitive changes
- sender allowlists
- destructive messaging automations
- broad gateway config rewrites
- secret handling
- anything that cannot be automatically rolled back

## Core Loop
1. Choose **one** hypothesis.
2. Change **one** small thing.
3. Run a fixed evaluation window.
4. Score the result.
5. Keep only if the score improves with no safety regression.
6. Log result and move to the next experiment.

## Owners
- **Lenny**: metric design, QA gates, rollback criteria
- **Macklemore**: gateway/runtime instrumentation and safe config surfaces
- **Rosie**: research synthesis and experiment design
- **Winnie**: GPU-heavy training/large-batch experimentation when local model training or search requires acceleration

## Canonical docs in this folder
- `METRICS.md` — what we score
- `PROGRAM.md` — experiment protocol and keep/discard rules
- `RUNBOOK.md` — how to run iterations safely
- `WINNIE_GPU_TRAINING.md` — GPU lane for training-based experiments

## Success condition
This loop is working if we can show, over repeated iterations:
- fewer repeated cron failures
- fewer repeated NOOP outputs
- fresher status files
- lower agent/tool failure rate
- lower noise per useful alert
- faster recovery from gateway/tool incidents
- more completed runs with attached evidence
