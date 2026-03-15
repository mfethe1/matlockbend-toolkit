---
name: autoresearch-project-loop
description: Run Karpathy-style autoresearch loops on any project repo and convert research or multi-agent output into an execution system. Use when you want a reusable self-improving loop with specialist agents, an orchestration layer, explicit score functions, experiment ledgers, keep-or-revert evaluation, and backlog bridging. Helpful for trading systems, growth/outreach experimentation, code-review swarms, reliability optimization, competitive teardown pipelines, and any layered agent workflow that should evolve against real outcomes.
---

# Autoresearch Project Loop

Run small autonomous research or improvement cycles, log every run, and feed validated findings into an execution backlog.

This skill supports two related patterns:
1. **Repo autoresearch** — improve one codebase or workflow through repeated small experiments.
2. **Evolutionary multi-agent loops** — run specialist agents in layers, score them against real outcomes, update trust weights, mutate the weakest prompt/policy, and keep or revert based on measured improvement.

## Core workflow
1. Define the target system in `AUTORESEARCH.md`.
2. Define the score function, evaluation window, and rollback rule before running anything.
3. If using a layered agent system, define:
   - specialist layers
   - synthesizer / decision layer
   - per-agent scorecards
   - trust-weight update rule
   - mutation rule for the weakest component
4. Intake each target as a queue manifest.
5. Run one small, reversible experiment at a time.
6. Write every run to an append-only ledger.
7. Score both:
   - **specialist quality**
   - **orchestration quality**
8. Keep the change only if the score improves inside the evaluation window; otherwise revert.
9. Bridge validated findings into `BACKLOG_AUTO.md` or the target backlog.

## What to generalize
When adapting a domain-specific system like ATLAS into a reusable loop:
- replace **Sharpe ratio** with a domain score function
- replace **trading days** with an evaluation window
- replace **market debate** with competing specialist hypotheses
- replace **portfolio manager / CIO** with an orchestrator or decision layer
- replace **best/worst analyst intuition** with explicit scorecards and measured outcomes

## Bundled files
Core files:
- `autoresearch_loop.py` — iteration runner for one repo
- `queue_manager.py` — queue + ledger helper
- `backlog_bridge.py` — append actionable items into `BACKLOG_AUTO.md`
- `AUTORESEARCH_TEMPLATE.md` — charter template
- `QUEUE_TEMPLATE.json` — target manifest template
- `LEDGER_EXAMPLE.jsonl` — example append-only ledger
- `AUTORESEARCH_QUEUE_README.md` — queue/ledger behavior reference
- `SYNTHETIC_PANEL_TEMPLATE.json` — 15-perspective rotating customer panel template
- `SYNTHETIC_PANEL_README.md` — customer-satisfaction and utility-value scoring model

Evolutionary-loop files:
- `references/evolutionary-loop-patterns.md` — layered-agent architecture and keep-or-revert loop design
- `references/domain-examples.md` — trading, growth, QA, and reliability examples
- `references/scorecard-schema.md` — schema for per-agent, per-layer, and orchestration scoring
- `references/atlas-gic-notes.md` — distilled notes from the public ATLAS repo pattern
- `scripts/update_darwinian_weights.py` — update bounded trust weights from scorecards
- `scripts/select_mutation_target.py` — choose the weakest agent/orchestrator target from recent results

## Quick start
Initialize queue folders at a repo or workspace root:
```bash
python3 skills/autoresearch-project-loop/queue_manager.py --root /path/to/root init
```

Enqueue a target:
```bash
python3 skills/autoresearch-project-loop/queue_manager.py \
  --root /path/to/root enqueue \
  --manifest skills/autoresearch-project-loop/QUEUE_TEMPLATE.json \
  --owner winnie
```

See the next jobs to run:
```bash
python3 skills/autoresearch-project-loop/queue_manager.py --root /path/to/root next --limit 2
```

Run one repo loop:
```bash
python3 skills/autoresearch-project-loop/autoresearch_loop.py \
  --repo /path/to/repo \
  --agent codex \
  --iterations 5 \
  --verify "npm test -- --passWithNoTests" \
  --stop-on-failure
```

Update bounded Darwinian trust weights from a scorecard file:
```bash
python3 skills/autoresearch-project-loop/scripts/update_darwinian_weights.py \
  --input /path/to/scorecards.json \
  --output /path/to/agent-weights.json
```

Select the next mutation target from recent results:
```bash
python3 skills/autoresearch-project-loop/scripts/select_mutation_target.py \
  --input /path/to/scorecards.json \
  --window 20
```

Bridge a validated finding into the execution backlog:
```bash
python3 skills/autoresearch-project-loop/backlog_bridge.py \
  --manifest /path/to/root/autoresearch/queue/karpathy-example.json \
  --backlog /path/to/root/BACKLOG_AUTO.md \
  --title "Ship adaptive onboarding pattern from target analysis" \
  --owner winnie \
  --priority P0 \
  --evidence reports/autoresearch/karpathy-example.md \
  --next-action "Design implementation spec and wire first slice into BuildBid"
```

## Operating rules
- Keep loops small, reversible, and test-gated.
- Do not let research terminate at a report; create backlog items for any validated build opportunity.
- Treat the ledger as append-only evidence.
- Score the synthesizer/orchestrator separately from specialists. This is the common bottleneck.
- Only mutate one important variable at a time when possible:
  - one prompt
  - one routing rule
  - one weighting rule
  - one synthesis instruction
- Bound trust weights so weak agents never disappear completely and strong agents do not dominate irreversibly.
- Prefer recent rolling windows over lifetime averages when selecting mutation targets.
- Use real outcomes whenever possible; avoid mock success criteria.

## Selection guidance
Read the reference files as needed:
- Read `references/evolutionary-loop-patterns.md` when designing a new layered system.
- Read `references/scorecard-schema.md` when defining metrics or writing score logs.
- Read `references/domain-examples.md` when adapting the loop to trading, outreach, QA, or ops.
- Read `references/atlas-gic-notes.md` when you want the public ATLAS pattern distilled into reusable mechanics.

## Useful patterns
- Repo + website teardown for competitors
- Internal codebase improvement loops
- Product inspiration extraction into build plans
- Growth-copy or outbound experimentation with keep-or-revert scoring
- Layered QA systems where specialists inspect auth, UX, security, and performance before a final gate
- Reliability loops where detectors, triagers, fixers, and a release gate are all scored separately
