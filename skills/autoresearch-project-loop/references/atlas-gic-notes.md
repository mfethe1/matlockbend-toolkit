# ATLAS / GIC Public Repo Notes

Source pattern distilled from the public repo README.

## Reusable mechanics
- Multiple specialist agents debate the environment from different vantage points.
- Agent outputs are organized in layers so weaker ideas are filtered before final synthesis.
- The system scores components against real outcomes instead of static benchmarks.
- The worst-performing component becomes the next mutation target.
- One targeted prompt/policy change is evaluated over a bounded window.
- Git is used as the keep-or-revert mechanism.
- Trust is not binary; bounded weights make good agents louder and weak agents quieter.

## What matters most
The strongest reusable insight is not "use trading agents."
It is: **the orchestration layer can be the bottleneck even when specialists improve.**

That means any repurposed system should explicitly measure:
- component quality
- final decision quality
- synthesis / orchestration quality

## Portable abstractions
Translate domain-specific language like this:
- Sharpe ratio -> primary score function
- trading days -> evaluation window
- CIO / portfolio manager -> orchestrator or final decision layer
- sector desk -> domain specialist
- alpha discovery -> novelty / exploration component
- CRO -> adversarial risk reviewer
- autonomous execution -> execution / rollout layer

## Safe repurposing rule
Do not cargo-cult the exact layer count.
Reuse the pattern only when the problem benefits from:
- competing specialist views
- explicit synthesis
- measurable outcomes
- reversible mutation
