# Memory Fabric (File-based + memU bridge)

## Commands
```bash
python3 tools/memory_fabric.py append-daily --text "Decision: ..." --source chat --tags decision,crm
python3 tools/memory_fabric.py ensure-heartbeat-state
python3 tools/memory_fabric.py synthesize-week --days 7 --max-items 30
```

## What it does
- Daily notes: append-only entries to `memory/YYYY-MM-DD.md`
- Heartbeat state guard: repairs/reset `memory/heartbeat-state.json` if corrupted
- Weekly synthesis: reads recent daily notes, extracts durable patterns, appends synthesis block to `MEMORY.md`
- memU bridge queue: every daily append and weekly synthesis writes a sync event to:
  - `artifacts/memory_fabric/memu_sync_queue.jsonl`

## Cron templates
- Weekly synthesis:
```cron
0 8 * * 1 /usr/bin/python3 /Users/mfethe/openclaw-shared/workspace/tools/memory_fabric.py synthesize-week --days 7
```
- Heartbeat state repair check (every 30 min):
```cron
*/30 * * * * /usr/bin/python3 /Users/mfethe/openclaw-shared/workspace/tools/memory_fabric.py ensure-heartbeat-state
```
