# memu_health_and_repair durable workflow

This document supplements the memU contract with the new durable workflow.

## Overview

`memu_health_and_repair` is a crash-resilient maintenance workflow that:
- performs memU health checks
- runs repair actions when unhealthy
- re-verifies health after repair
- retries failures with configurable backoff
- escalates and emits events when max retries are exceeded
- resumes automatically from persisted state after process restarts

State is stored in JSON files (`state_dir`) to allow resume across restarts.

## API

The implementation lives in:

- `src/jiraflow/maintenance/memu_health_workflow.py`

Primary class:

- `MemUHealthAndRepairWorkflow`

Constructor inputs:

- `run_id`: stable run identifier
- `health_check`: async callable `({attempt, state}) -> bool | dict`
- `repair`: async callable `({attempt, state}) -> bool | dict`
- `state_dir`: path where run state JSON files are stored
- `max_attempts`: number of repair/verify cycles before escalation
- `retry_delays_seconds`: backoff schedule (for example `[5, 30, 120]`)
- `on_event`: optional callback for each workflow event
- `publish_to_jetstream`: set `True` to attempt JetStream emit on each event

## Event model

Each event includes:

- `workflow`: always `memu_health_and_repair`
- `run_id`
- `event` (`workflow_started`, `health_check_started`, `repair_started`, ...)
- `status`, `step`, `attempt`, `timestamp`
- optional payload like `ok`, `message`, `reason`, `repaired`

## Example

```python
from jiraflow.maintenance.memu_health_workflow import MemUHealthAndRepairWorkflow

workflow = MemUHealthAndRepairWorkflow(
    run_id="manual-check-1",
    health_check=my_memu_health_check,
    repair=my_memu_repair,
    state_dir="/tmp/memu-workflow",
    max_attempts=3,
    retry_delays_seconds=[5, 30, 120],
)

state = await workflow.run()
print(state.status, state.attempt, state.repaired)
```

If `JETSTREAM_URL` is set, events are also published to
`JETSTREAM_SUBJECT` (default `memu.workflow.events`) using best-effort emit.
