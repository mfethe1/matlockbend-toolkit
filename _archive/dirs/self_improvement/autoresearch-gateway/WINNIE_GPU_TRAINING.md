# Winnie GPU Training Lane

## Purpose
Use available GPU capacity to accelerate the parts of autoresearch that actually benefit from compute-heavy search.

This is **not** for arbitrary gateway changes. It is for high-throughput evaluation or model/prompt search supporting the gateway self-improvement loop.

## Best Use Cases
1. **Prompt ranking at scale**
   - Evaluate many prompt/policy variants on historical traces
   - Rank them by evidence compliance, clarity, and recovery quality

2. **Policy search**
   - Search over candidate operating instructions for:
     - escalation behavior
     - evidence gating
     - anti-NOOP response policy
     - failure-recovery messaging

3. **Trace replay evaluation**
   - Replay historical logs/transcripts against candidate prompt stacks
   - Score outputs using the metrics in `METRICS.md`

4. **Small-model or local scorer training**
   - Train or fine-tune a lightweight classifier/scorer for:
     - useful alert vs noisy alert
     - evidence present vs missing
     - true incident vs false alarm
     - repeated NOOP vs meaningful update

## Inputs Winnie Needs
- historical runs / transcripts / alert logs
- labeled examples of good vs bad outputs
- candidate prompt variants or policy variants
- clear optimization target from `METRICS.md`

## Required Outputs
Every GPU run should produce:
- experiment id
- training/eval dataset used
- metric target
- top-ranked variant(s)
- failure modes found
- recommendation: keep testing / deploy to eval / discard

## Rules
- GPU training does **not** bypass the normal gateway keep/discard flow
- nothing goes live without the regular evaluation window
- optimize for operational quality, not benchmark vanity
- prefer simple rankers/classifiers before large training jobs

## Suggested First GPU Tasks
1. Build a classifier for NOOP vs meaningful update
2. Build a classifier for evidence-present vs evidence-missing
3. Rank prompt variants for completion-message usefulness
4. Score escalation-policy variants on historical traces

## Hand-off Back to Lenny/Macklemore
Winnie should hand back:
- best candidate variant
- expected metric gain
- confidence level
- deployment risk
- recommended evaluation window for live testing
