# ccr-graph — CCR Graph-Engineering Standard

The team standard for running **Claude Code loops and dynamic workflows on local/
federated models** through Claude Code Router (CCR). Verified green on Mack
(2026-08-29): 18/18 direct `/v1/messages` probes + 4 agent-level tasks +
cancellation with zero orphaned children, across `qtoken/qwen3.8-max`,
`qtoken/deepseek-v4-pro-0813`, `zai/glm-5.3`.

## Model registry (SSOT: CCR sqlite registry, port 3456)

| Model | Use for | Notes |
|---|---|---|
| `qtoken/qwen3.8-max` | default implementation loops | thinking blocks; fast |
| `qtoken/deepseek-v4-pro-0813` | bulk/swarm loops | cheapest, fastest |
| `zai/glm-5.3` | high-stakes single agent | strong agentic loops, does its own TDD |

CCR serves the Anthropic `/v1/messages` shape on `127.0.0.1:3456`; auth = the
`local-gateway` key from `~/.claude-code-router/config.sqlite` (api_keys table).

## Components

| File | Purpose |
|---|---|
| `bootstrap-ccr.sh` | idempotent host setup: install CCR, merge registry, probe |
| `probe.py` | read-only verification matrix (text/stream/tools/continuation/recovery) |
| `loop-launch.sh` | start a graph loop with lifecycle registry entry |
| `loop-kill.sh` | clean process-group cancellation (INT→TERM→KILL, orphan assert) |
| `keeper.py` | cron check-ins: status, staleness strikes, done/fail detection |

## Rules (non-negotiable)

1. **Always pass `--model` explicitly** (`qtoken/qwen3.8-max` etc). Without it
   Claude Code discovers `claude-opus-5[1m]` from the gateway, which CCR can't
   route → `400 All target providers failed`.
2. **Launch loops in their own process group** (loop-launch does this via
   fork+setsid). Killing the wrapper PID alone orphans the real claude process —
   proven in the cancellation test.
3. **Cancel via process group**: `kill -INT -- -PGID` (or `loop-kill.sh`). Never
   `pkill -f claude` (kills other agents' sessions).
4. **Never a first write to a shared repo.** Loops run in disposable repos or
   worktrees; work lands through the normal git gates (AGENTS.md).
5. **Every loop gets a registry entry** (`~/.ccr-loop/jobs/<task-id>.json`) and
   keeper check-ins until `done`/`failed`/`killed` — per claude-session-lifecycle.
6. Keys live in `~/.hermes/.env` (`QTOKEN_API_KEY`, `GLM_API_KEY`); bootstrap
   reads them locally, never takes keys as args, never prints them.

## Cron pattern (routine check-ins until done)

```
*/10 * * * *  python3 ~/openclaw-shared/workspace/ccr-graph/keeper.py
```

Keeper prints one line per job (`RUNNING tools=N checks=N log=…B last: …`),
marks DONE when a result event lands, FAILED when the process died without one,
and raises STALE strikes (exit 2 at ≥2 strikes) — it never kills a job just
because time passed. Deliver keeper output to the dispatching channel so the
loop reports back until it's done.

## Quick start

```bash
# one-time per host
bash ccr-graph/bootstrap-ccr.sh

# launch a loop
bash ccr-graph/loop-launch.sh demo-fix ~/some-disposable-repo \
  "Fix the failing test in src/ and run the suite until green." \
  qtoken/qwen3.8-max

# check on it (same thing cron does)
python3 ccr-graph/keeper.py

# cancel cleanly
bash ccr-graph/loop-kill.sh demo-fix
```

## Known pitfalls (from the 2026-08-29 validation run)

- Wrapper forks → SIGINT to wrapper PID only orphans children (use group kill).
- `stream-json` events interleave hook noise; filter `type=="assistant"` blocks.
- Formatter hooks can re-touch edited files mid-loop — verify final state on disk.
- CCR registry changes require `ccr stop && ccr start` (no hot reload).
