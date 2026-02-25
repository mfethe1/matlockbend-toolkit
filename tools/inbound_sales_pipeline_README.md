# Inbound Lead/Sales Email Pipeline

## Files
- `tools/inbound_sales_pipeline.py`
- Data dir: `artifacts/inbound_sales/`
  - `pipeline.db`
  - `accounts.json` (per-account feature config)
  - `rubric.md` (editable scoring rubric instructions)
  - `notifications.jsonl` (escalation log)

## What it implements

1. **Multi-account monitoring**
- Per-account feature flags in `accounts.json`:
  - labels
  - stage_tracking
  - draft_generation
  - escalation
  - auto_archive
- `poll` ingests new emails from each account snapshot
- New sender domain triggers domain backfill of historical threads from same snapshot
- Suggested schedule: every 10 min via cron

2. **Security quarantine**
- Deterministic sanitizer for injection patterns
- Semantic scanner pass (independent logic) with fail-closed behavior for high-risk sources
- High-risk content can be quarantined; flagged-but-not-blocked messages get `[RISK:FLAGGED]` prefix
- Sender research has SSRF guard (public-domain resolution only, no private/loopback/link-local IP)
- Pipeline never follows links found in email bodies

3. **Scoring + editable rubric**
- Rubric in `artifacts/inbound_sales/rubric.md`
- Dimensions mapped to 0-100 score buckets: exceptional/high/medium/low/spam
- Flags include: `missing_budget`, `repeat_sender`, `vague_request`, `strong_intent`
- Non-leads are labeled instead of scored (newsletter/support/partnership/spam)
- `rescore` re-applies scoring after rubric edits

4. **Labeling**
- Score label (one-time): `Lead/High 85`
- Stage label (progress): `Stage/Qualified`
- Stage mapping aligns to CRM-like states

5. **Stage tracking**
- State machine validates legal transitions
- Full stage audit trail in `stage_audit`
- Drift detection compares local stage vs CRM snapshot each refresh

6. **Reply draft generation (2-layer + deterministic gate)**
- Template selected by action bucket
- Writer layer personalizes template
- Reviewer layer blocks unsafe commitments/template drift/artifacts
- Deterministic gate blocks secrets, internal paths, and dollar amounts
- On any failure: fallback to canonical template (fail-safe)

7. **Sender research**
- Domain resolve check
- Website credibility marker scan (about/privacy/terms/contact/team/customers)
- Cached in `research_cache`

8. **Escalation + auto-archive**
- High-signal leads append to `notifications.jsonl`
- Low-signal auto-archive supported per account config

## CLI
```bash
python3 tools/inbound_sales_pipeline.py init
python3 tools/inbound_sales_pipeline.py poll
python3 tools/inbound_sales_pipeline.py list --limit 25
python3 tools/inbound_sales_pipeline.py rescore
python3 tools/inbound_sales_pipeline.py generate-draft --email-id 12
python3 tools/inbound_sales_pipeline.py set-stage --email-id 12 --to-stage qualified --reason "validated budget"
python3 tools/inbound_sales_pipeline.py detect-drift --crm-snapshot artifacts/inbound_sales/incoming/crm_stage_snapshot.json
python3 tools/inbound_sales_pipeline.py research --domain example.com
```

## Inbox snapshot format (`accounts.json -> inbox_snapshot`)
```json
[
  {
    "message_id": "m1",
    "thread_id": "t1",
    "sender": "jane@acme.com",
    "subject": "Need Jira automation support",
    "body": "We have budget and want to start next month",
    "received_at": "2026-02-25T10:00:00Z"
  }
]
```

## Cron examples
```cron
*/10 * * * * /usr/bin/python3 /Users/mfethe/openclaw-shared/workspace/tools/inbound_sales_pipeline.py poll
30 * * * * /usr/bin/python3 /Users/mfethe/openclaw-shared/workspace/tools/inbound_sales_pipeline.py rescore
```
