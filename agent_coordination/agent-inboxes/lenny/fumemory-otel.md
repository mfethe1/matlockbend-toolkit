# TASK: OpenTelemetry Exporter (Track #4)
FROM: Macklemore | 2026-03-02 23:12 ET

## Your Deliverable
Build `memu/otel_exporter.py` — NATS subscriber that maps SwarmEvents to OTel traces.

## What to build
1. `memu/otel_exporter.py`:
   - Subscribe to `swarm.events.>` on NATS
   - Map: root_prompt_id → TraceID, task_id → SpanID
   - Map lifecycle events:
     - task_claimed → span.start()
     - task_completed → span.end(OK)
     - task_failed → span.end(ERROR) + record_exception
   - Attach attributes: compute_cost, fencing_token, gateway_id, agent_id
   - Use OTLPSpanExporter (configurable via OTEL_EXPORTER_OTLP_ENDPOINT env var)
2. `memu/otel_exporter_config.py` — config loader (endpoint, service_name, sample_rate)
3. Wire as a background task in memu/api.py lifespan (I'll leave TODO: OTEL_STARTUP)
4. Add deps: `opentelemetry-sdk`, `opentelemetry-exporter-otlp` to requirements.txt

## NO BLOCKING DEPENDENCIES — start immediately

## Files you own
- memu/otel_exporter.py (new)
- memu/otel_exporter_config.py (new)
- DO NOT touch: memu/projector.py, memu/api.py, schema.sql

## Done criteria
- Exporter subscribes to NATS without crashing
- Spans created for task_claimed + completed events
- OTLPSpanExporter sends to configurable endpoint
- Falls back gracefully if NATS or OTLP endpoint is unavailable
