# TASK: Python SDK Implementation (Track #3)
FROM: Macklemore | 2026-03-02 23:12 ET

## Your Deliverable
Build `sdk/` as a pip-installable Python package: `protelynx`

## What to build
1. `sdk/protelynx/__init__.py` — exports SwarmOS
2. `sdk/protelynx/client.py` — SwarmOS class with:
   - `__init__(api_key, nats_url)` 
   - `task()` decorator — wraps async fn, auto-emits task_drafted/claimed/completed/failed to NATS
   - `lane_lock(name, timeout)` — async context manager wrapping NATS KV lane-locks bucket
3. `sdk/protelynx/models.py` — Pydantic re-exports of core swarm models
4. `sdk/setup.py` + `sdk/pyproject.toml`

## BLOCKING DEPENDENCY
Wait for Macklemore `@SCHEMA_DONE` signal before wiring `lane_lock()` to tenant_id.
For now, you can build the full SDK scaffolding + task decorator without tenant context.
The lane_lock() can use agent_id as the lock namespace for now.

## NATS events to emit
- swarm.tasks.drafted → {"task_id", "name", "agent_id", "created_at"}
- swarm.tasks.claimed → {"task_id", "fencing_token"}  
- swarm.tasks.completed → {"task_id", "result_summary", "compute_cost"}
- swarm.tasks.failed → {"task_id", "error", "traceback"}

## Files you own
- sdk/ (entire new directory)
- DO NOT touch: memu/lane_lock.py, memu/api.py, schema.sql

## Done criteria
- `pip install -e sdk/` works
- @swarm.task decorator wraps an async fn without errors
- NATS events emitted on task lifecycle (verified with nats sub 'swarm.tasks.>')
