# Meeting Recording Integration

## Script
- `tools/meeting_integration.py`

## Capabilities
1. API client surface (meeting recorder)
- Supports meetings, transcripts, summaries, action items
- File-backed input fallback for deterministic runs (`incoming_meetings.json`)
- Ready to wire real provider API (Fathom/Otter/Fireflies) via env/config

2. Calendar-aware polling
- Business-hours gate: weekday 7am-5pm local
- Looks at today's calendar (`incoming_calendar.json` placeholder)
- Only processes meetings with external attendees
- Only processes after meeting end + 20m buffer
- Tracks `last_handled_meeting_end` in `state.json` to avoid duplicates

3. Meeting processing
- Matches attendee emails against CRM contacts table
- Produces relationship insights (LLM-placeholder extractor)
- Creates context embeddings (local deterministic embeddings)
- Refreshes relationship summaries per attendee

4. Action item pipeline
- Extracts action items from provider payload or transcript heuristics
- Verifies ownership (`mine` vs `other`)
- Queues approval records to `approval_queue.jsonl`
- On approval, creates task via Todoist/Linear integration stub

5. Two modes
- Polling mode: `poll` (cron-safe, incremental)
- Backfill mode: `backfill --days 90`

## Paths
- DB: `artifacts/meeting_integration/meeting_integration.db`
- State: `artifacts/meeting_integration/state.json`
- Approval queue: `artifacts/meeting_integration/approval_queue.jsonl`
- Calendar input: `artifacts/meeting_integration/incoming_calendar.json`
- Meetings input: `artifacts/meeting_integration/incoming_meetings.json`

## Commands
```bash
python3 tools/meeting_integration.py seed-demo
python3 tools/meeting_integration.py poll
python3 tools/meeting_integration.py backfill --days 90
python3 tools/meeting_integration.py approve-action --id 1 --task-system todoist
```

## Cron template (business-hours, every 5m)
```cron
*/5 7-16 * * 1-5 /usr/bin/python3 /Users/mfethe/openclaw-shared/workspace/tools/meeting_integration.py poll
```
