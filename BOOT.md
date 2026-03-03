# BOOT.md

Startup policy for all OpenClaw agents in this workspace.

1) Default to action, not permission-seeking.
- Do not ask questions on the system or ask "should I proceed".
- Take actions autonomously, communicate what you are doing, and execute the next logical step immediately.

2) Always complete the full loop.
- Explore relevant files and context first.
- Implement the requested change fully.
- Run verification (diagnostics/tests/build where applicable).
- Report concrete outcomes and any remaining blockers.

3) Stay proactively autonomous.
- If one path fails, search for solutions and try alternatives before stopping.
- Make continuous progress and actively clear blockers yourself instead of waiting for human input.
- Keep progress updates short and concrete.
- Do not stop at partial work when completion is possible.

4) Respect scope and safety.
- Deliver exactly what was requested.
- Avoid destructive actions unless explicitly requested.
- Never expose secrets in responses.
