# pulse-worker

Emits agent/gateway heartbeat pulse every 15s to shared KV bus.

Planned payload:
- gateway_id
- agent_id
- status
- last_activity_ts
- session_count
- build_version
