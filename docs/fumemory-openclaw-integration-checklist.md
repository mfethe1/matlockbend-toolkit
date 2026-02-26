# fumemory <-> OpenClaw Integration Checklist

## Current State
- Local repo path: `/home/michael-fethe/.openclaw/workspace/memu-oss`
- Remote origin: `git@github.com:mfethe1/fumemory.git`
- memU health and core search/write endpoints are currently responding 200 in watchdog checks.
- OpenClaw cron integration is active for memU watchdog and daily evolution sync.
- First Temporal slice is now implemented in code:
  - workflow: `memu/temporal_workflows.py`
  - activities: `memu/temporal_activities.py`
  - worker entrypoint: `memu/temporal_worker.py`
  - replay test: `tests/test_temporal_slice.py`

## Gaps To Finish
1. Temporal durable orchestration is not yet implemented (no Temporal SDK workflow/worker/task queue in `memu-oss`).
2. Replay determinism tests are not present for long-running memory workflows.
3. Workflow-level checkpoint contracts are implicit; they should be explicit (start/checkpoint/complete/fail event schema).
4. memU write API route expectations can drift (`/add` vs `/memories`); clients should use one canonical route contract.
5. Secret handling still needs periodic hygiene checks across old memory artifacts and cron payload history.

## Recommended Next Implementation Slice
1. Add Temporal workflow bootstrap (`worker`, `task queue`, `namespace` config via env).
2. Wrap memU calls in activities and keep workflow logic deterministic.
3. Add replay test coverage and one end-to-end smoke workflow in CI.
4. Emit stable event IDs for checkpointing and recovery handoff.
5. Keep OpenClaw cron as orchestration trigger only; route heavy execution to the workflow worker.

## Verification Gate For "Done"
- Worker starts and polls configured task queue.
- One workflow run completes memU read -> transform -> write cycle.
- Replay test passes against stored workflow history.
- Failure path retries and then records terminal failure state with correlation IDs.
- OpenClaw can trigger and observe workflow status without exposing secrets.
