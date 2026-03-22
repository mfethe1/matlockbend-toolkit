# Predictive Task Queue
Last updated: 2026-03-04T00:00:00Z

## High Confidence Predictions (>80% — execute automatically)
- [ ] Run tests after any code update (confidence: 90%, trigger: file edit in src/)
- [ ] Restart openclaw-gateway after openclaw npm update (confidence: 90%, trigger: `npm update -g openclaw`)
- [ ] Remount Edrive after network recovery (confidence: 88%, trigger: Edrive unavailable > 5 min)
- [ ] Update MEMORY.md after weekly retro (confidence: 85%, trigger: Sunday 10 AM retro complete)
- [ ] Update docs after feature addition (confidence: 85%, trigger: new feature PR merged)
- [ ] Rotate model fallback chain after model deprecation notice (confidence: 82%, trigger: model 404/deprecation error)

## Medium Confidence Predictions (60–80% — queue for review)
- [ ] Add changelog entry after config change (confidence: 75%, trigger: openclaw.json modified)
- [ ] Restart affected service after config change (confidence: 75%, trigger: service config file modified)
- [ ] Audit cron jobs after system update (confidence: 70%, trigger: openclaw version bump)
- [ ] Compact/prune session memory after 30d accumulation (confidence: 68%, trigger: session count > 2000)
- [ ] Update BACKLOG.md after new task discovered in heartbeat (confidence: 65%, trigger: heartbeat surfaces untracked work)
- [ ] Notify team after revenue blocker detected (confidence: 62%, trigger: revenue metric stale > 24h)

## Pattern Library
| Pattern | Confidence | Notes |
|---------|-----------|-------|
| Code update → run tests | 90% | Apply to all src/ changes |
| Feature add → update docs | 85% | Check AGENTS.md + project README |
| Config change → restart service | 75% | Especially openclaw-gateway |
| Model error → check fallback chain | 80% | Verify all fallbacks are valid |
| Edrive down → switch to local mirror | 88% | Auto-degrade without error |
| Cron 3× identical → pause + alert | 95% | Hard rule, not prediction |
| Weekly retro → MEMORY.md update | 85% | Every Sunday 10 AM |
| Sprint end → update BACKLOG priorities | 78% | Every 2 weeks |

## Execution Log
<!-- Automatically updated by prediction-log.jsonl entries -->
<!-- Last executed predictions tracked in prediction-log.jsonl -->

