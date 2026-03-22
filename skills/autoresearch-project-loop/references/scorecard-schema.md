# Scorecard Schema

Use a simple JSON structure so runs are easy to aggregate.

## Example
```json
{
  "window": "2026-03-01/2026-03-07",
  "score_function": "qualified_reply_rate",
  "records": [
    {
      "agent_id": "pain-extractor",
      "layer": "specialist",
      "primary_score": 0.18,
      "secondary_scores": {
        "novelty": 0.61,
        "precision": 0.73
      },
      "samples": 84,
      "weight": 1.0
    },
    {
      "agent_id": "campaign-orchestrator",
      "layer": "orchestrator",
      "primary_score": 0.11,
      "secondary_scores": {
        "guardrail_violations": 0,
        "evidence_utilization": 0.42
      },
      "samples": 84,
      "weight": 1.0
    }
  ]
}
```

## Required fields
- `window`: evaluation window label
- `score_function`: name of the primary metric
- `records[]`: one entry per scored component

## Record fields
- `agent_id`: stable component identifier
- `layer`: `specialist`, `filter`, `risk`, `execution`, or `orchestrator`
- `primary_score`: scalar used for ranking
- `secondary_scores`: optional dictionary of supporting metrics
- `samples`: number of observations behind the score
- `weight`: current trust weight before update

## Recommended extras
- `mutation_candidate`: boolean
- `notes`: short qualitative explanation
- `commit`: git SHA for the active prompt/policy version
- `prompt_version`: explicit prompt or policy version string

## Rules
- Keep the primary score direction consistent. Higher should always be better.
- Record sample counts so tiny windows do not dominate decisions.
- Score orchestrators and specialists in the same file, but keep distinct `layer` values.
- Preserve prior windows; do not overwrite history.
