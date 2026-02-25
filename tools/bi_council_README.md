# Business Intelligence Council

## Delivered

`tools/bi_council.py` implements:

1. **Data sync layer** (separate SQLite per source)
- Team chat -> `artifacts/bi_council/team_chat.db`
- Project management -> `artifacts/bi_council/project_mgmt.db`
- CRM / sales -> `artifacts/bi_council/crm_sales.db`
- Social analytics -> `artifacts/bi_council/social_analytics.db`
- Financial exports -> `artifacts/bi_council/financial.db`

2. **Independent expert architecture**
- Experts: `GrowthStrategist`, `RevenueGuardian`, `OperationsAnalyst`, `ContentStrategist`, `MarketAnalyst`, `CFO`
- Each expert receives only tagged source domains + cross-domain brief
- Experts run in parallel (`ThreadPoolExecutor`)

3. **Synthesis pass**
- Produces ranked recommendations with rationale/confidence
- Stores run snapshots + expert outputs + recommendation history in `artifacts/bi_council/council.db`

4. **Delivery + deep dive + feedback loop**
- Nightly digest text: `digest`
- Recommendation exploration: `list-recs`
- Feedback tuning state: `feedback --decision accepted|rejected|produced`

5. **Model routing**
- Expert model default: `opus` (`--expert-model` / `BI_EXPERT_MODEL`)
- Synth model default: `sonnet` (`--synth-model` / `BI_SYNTH_MODEL`)

---

## CLI

```bash
python3 tools/bi_council.py init

python3 tools/bi_council.py sync-chat --input-json /path/chat.json
python3 tools/bi_council.py sync-pm --input-json /path/pm.json
python3 tools/bi_council.py sync-crm --input-json /path/crm.json
python3 tools/bi_council.py sync-social --input-json /path/social.json
python3 tools/bi_council.py sync-financial --input-json /path/financial.json

python3 tools/bi_council.py run --expert-model opus --synth-model sonnet
python3 tools/bi_council.py digest
python3 tools/bi_council.py list-recs --status pending --limit 20
python3 tools/bi_council.py feedback --rec-id 12 --decision accepted --note "Ship this in next sprint"
```

---

## JSON input schemas (minimal)

### chat.json
```json
[{"ts":"2026-02-25T00:00:00Z","channel":"telegram","author":"mike","text":"shipping now","tags":"ops,revenue"}]
```

### pm.json
```json
[{"ts":"2026-02-25T00:00:00Z","project":"JiraFlow","status":"in_progress","tags":"delivery"}]
```

### crm.json
```json
[{"ts":"2026-02-25T00:00:00Z","account":"Acme","stage":"demo_booked","amount":1200,"tags":"pipeline"}]
```

### social.json
```json
[{"ts":"2026-02-25T00:00:00Z","platform":"x","metric":"engagement_rate","value":0.034,"tags":"content"}]
```

### financial.json
```json
[{"ts":"2026-02-25T00:00:00Z","category":"mrr","amount":5400,"currency":"USD","tags":"finance"}]
```

---

## Cron schedule template

```cron
# Team chat sync every 3 hours
0 */3 * * * /usr/bin/python3 /Users/mfethe/openclaw-shared/workspace/tools/bi_council.py sync-chat --input-json /Users/mfethe/openclaw-shared/workspace/artifacts/bi_council/incoming/chat.json

# PM + CRM every 4 hours
15 */4 * * * /usr/bin/python3 /Users/mfethe/openclaw-shared/workspace/tools/bi_council.py sync-pm --input-json /Users/mfethe/openclaw-shared/workspace/artifacts/bi_council/incoming/pm.json
20 */4 * * * /usr/bin/python3 /Users/mfethe/openclaw-shared/workspace/tools/bi_council.py sync-crm --input-json /Users/mfethe/openclaw-shared/workspace/artifacts/bi_council/incoming/crm.json

# Social daily (early morning)
5 5 * * * /usr/bin/python3 /Users/mfethe/openclaw-shared/workspace/tools/bi_council.py sync-social --input-json /Users/mfethe/openclaw-shared/workspace/artifacts/bi_council/incoming/social.json

# Financial daily from export
10 5 * * * /usr/bin/python3 /Users/mfethe/openclaw-shared/workspace/tools/bi_council.py sync-financial --input-json /Users/mfethe/openclaw-shared/workspace/artifacts/bi_council/incoming/financial.json

# Nightly council run + digest generation
30 22 * * * /usr/bin/python3 /Users/mfethe/openclaw-shared/workspace/tools/bi_council.py run --expert-model opus --synth-model sonnet
35 22 * * * /usr/bin/python3 /Users/mfethe/openclaw-shared/workspace/tools/bi_council.py digest
```
