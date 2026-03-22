# Evolutionary Loop Patterns

## Core model
Treat prompts, policies, routing rules, and synthesis instructions as tunable weights.

Loop:
1. Run the current system on real tasks.
2. Score outputs against a predefined score function.
3. Find the weakest component over a rolling window.
4. Propose one targeted mutation.
5. Evaluate during a bounded window.
6. Keep if score improves; otherwise revert.

## Layered-agent architecture
Use layered systems when the work benefits from narrowing the decision space before final synthesis.

Typical pattern:
- Layer 1: environment scan / context gathering
- Layer 2: domain specialists
- Layer 3: thesis filters or philosophy filters
- Layer 4: risk / novelty / execution / synthesis

## Mandatory score surfaces
Always score at least three surfaces:
1. **Component score** — how good each specialist was at its own job
2. **Decision score** — whether the final system recommendation was good
3. **Orchestration score** — whether the right evidence was surfaced, weighted, and synthesized

If you only score final outcomes, the orchestrator can hide specialist failure.
If you only score specialists, good ideas can still be ruined by bad synthesis.

## Mutation strategy
Prefer targeted mutations over full rewrites.

Good targets:
- weakest rolling-score specialist
- low-signal/high-confidence specialist
- orchestrator that ignores strong evidence
- risk layer that misses correlated failure
- execution layer that turns good analysis into poor action

Good mutation units:
- prompt clause
- evidence-ranking rule
- conflict-resolution rule
- sizing / prioritization rule
- escalation threshold

## Weighting strategy
Bound trust weights.

Example:
- min weight: 0.3
- max weight: 2.5
- top quartile: weight *= 1.05
- bottom quartile: weight *= 0.95

Why bound weights:
- weak agents may recover after mutation
- strong agents should not permanently silence diversity
- bounded diversity reduces local maxima traps

## Evaluation-window design
Use a window long enough to avoid noise and short enough to keep iteration speed.

Examples:
- trading: 5-20 trading days
- outreach: 50-200 sends or 1-2 weeks
- QA: 10-30 deploys or a sprint
- reliability: 1-2 incident cycles or a week of production traffic

## Keep-or-revert rules
Define before the run:
- primary score
- minimum sample size
- guardrail metrics
- maximum tolerated regression

Example:
- keep if primary score improves by >= 5%
- reject if success improves but risk, complaints, or rollback count worsens beyond threshold

## Anti-patterns
- Mutating multiple components at once without attribution
- Judging by vibes instead of predefined metrics
- Letting reports die without backlog conversion
- Overweighting a star component until the system loses diversity
- Ignoring the synthesizer because specialists look strong
