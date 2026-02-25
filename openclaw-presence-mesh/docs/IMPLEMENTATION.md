# Implementation Notes

## Event Envelope
All events should include:
- `event_id`
- `gateway_id`
- `agent_id`
- `event_type`
- `entity_id`
- `ts`
- `version`
- `payload`

## KV Keys
- `agent/<agent_id>/pulse`
- `locks/<lane>/<task_id>`

## API Targets
- `GET /presence`
- `GET /tasks`
- `GET /metrics`
- `GET /events`

## Reliability
- idempotency by `event_id`
- optimistic concurrency for mutable records
- lease heartbeat for task claims
