# Gateway Autoresearch Runbook

## Objective
Run safe, measurable, repeatable experiments on the gateway agentic setup.

## Before Starting
1. Pick one mutation surface from `PROGRAM.md`.
2. Choose one metric from `METRICS.md` as the primary target.
3. Capture a baseline snapshot.
4. Define rollback conditions before making the change.

## Experiment Template

```md
# Experiment: <id>
Owner: <agent>
Date: <YYYY-MM-DD>
Surface: <file/system area>
Primary metric: <metric>
Window: <fast|medium|slow>

## Hypothesis
...

## Baseline
- cron failure rate:
- duplicate/NOOP rate:
- status staleness rate:
- evidence compliance:

## Change
...

## Result
...

## Decision
keep | discard

## Rollback Note
...

## Next
...
```

## Cadence by Agent
- **Lenny:** QA gate, score validation, rollback call
- **Macklemore:** instrumentation, runtime changes, health verification
- **Rosie:** idea generation, external research synthesis, experiment prioritization
- **Winnie:** GPU/model-training lane, long-batch search, prompt-search experiments that benefit from acceleration

## Training vs Gateway Split
Not every autoresearch experiment needs GPUs.

### Use normal gateway loop for:
- prompt changes
- cron tuning
- retry tuning
- status freshness
- alert noise suppression

### Use GPU lane for:
- local model fine-tuning or scoring-model experiments
- ranking candidate prompts/policies at scale
- running batch evaluations on large traces
- search over policy variants where throughput matters

## Keep Thresholds
Default keep threshold:
- composite score improves by **>= 2 points**, or
- primary metric improves materially with no holdout regression

## Discard Thresholds
Discard immediately if:
- new repeated failure pattern appears
- missed-incident risk increases
- output becomes more confusing/noisy
- rollback is unclear
- manual rescue is required for a previously autonomous path

## Artifacts to Save
For every experiment, save:
- markdown note in this folder or sibling experiments folder
- metric snapshot before/after
- any relevant log snippets
- final keep/discard verdict

## First 5 Experiments Recommended
1. repeated cron summary dedupe
2. stale-status SLA enforcement
3. evidence-required completion policy
4. overnight pulse suppression
5. repeated tool-failure cooldown logic
