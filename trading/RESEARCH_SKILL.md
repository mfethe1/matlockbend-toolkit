# Research Skill (Any Topic)

Use this to rapidly convert videos/links into actionable system upgrades.

## Command
```bash
python3 /Users/mfethe/openclaw-shared/workspace/trading/scripts/topic_research_skill.py "<topic>" <url1> <url2> ...
```

## Output
- Writes a brief to `/Users/mfethe/openclaw-shared/workspace/research/topic_research_<date>.md`
- Includes:
  - source summaries
  - claims/evidence section
  - implementation checklist
  - experiment plan

## Companion Video Pipeline
```bash
/Users/mfethe/openclaw-shared/workspace/trading/scripts/video_intel_pipeline.sh <url1> <url2> ...
```
Generates:
- `trading/research/video_strategy_synthesis_<date>.md`
- feature scoring and stack recommendations
