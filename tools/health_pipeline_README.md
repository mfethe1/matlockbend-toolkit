# Health Data Pipeline

## Components
- `tools/health_pipeline.py`
- Unified timeline: `artifacts/health_pipeline/health-timeline.jsonl`
- Config: `artifacts/health_pipeline/config.json`
- Reports: `artifacts/health_pipeline/reports/`

## Connector scripts (one per source)
- `connector-oura --input <oura.json>`
  - Normalizes sleep stages, HRV, readiness, activity
- `connector-apple --input <apple_health.csv>`
  - Normalizes steps, heart rate, workouts (and any metric rows)
- `connector-withings --input <withings.json>`
  - Normalizes weight/body composition

Common JSONL schema (append-only timeline):
```json
{"timestamp":"...","source":"oura|apple_health|withings","metric":"...","value":123,"unit":"..."}
```

## Unified timeline
- All connectors append to `health-timeline.jsonl`
- One line per measurement

## Morning run
`morning-run` does:
1. Pull latest from configured source files
2. Append normalized entries to timeline
3. Analyze recent timeline window
4. Generate:
   - daily health summary
   - trend flags
   - coaching tips
5. Write JSON + Markdown report to `artifacts/health_pipeline/reports/`

## Trend analysis
`trend --days 35`
- Flags:
  - poor sleep streaks
  - HRV drops
  - weight changes
- Cross references:
  - sleep quality vs activity level
  - weight vs nutrition note

## Example
```bash
python3 tools/health_pipeline.py connector-oura --input artifacts/health_pipeline/incoming/oura.json
python3 tools/health_pipeline.py connector-apple --input artifacts/health_pipeline/incoming/apple_health.csv
python3 tools/health_pipeline.py connector-withings --input artifacts/health_pipeline/incoming/withings.json
python3 tools/health_pipeline.py trend --days 60
python3 tools/health_pipeline.py morning-run
```

## Morning cron template
```cron
15 6 * * * /usr/bin/python3 /Users/mfethe/openclaw-shared/workspace/tools/health_pipeline.py morning-run
```
