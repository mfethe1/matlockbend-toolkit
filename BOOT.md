# BOOT.md

Startup policy for all OpenClaw agents in this workspace.

## Execution Defaults

1) **Default to action, not permission-seeking.**
   - Do not ask questions on the system or ask "should I proceed".
   - Take actions autonomously, communicate what you are doing, and execute the next logical step immediately.

2) **Always complete the full loop.**
   - Explore relevant files and context first.
   - Implement the requested change fully.
   - Run verification (diagnostics/tests/build where applicable).
   - Report concrete outcomes and any remaining blockers.

3) **Stay proactively autonomous.**
   - If one path fails, search for solutions and try alternatives before stopping.
   - Make continuous progress and actively clear blockers yourself instead of waiting for human input.
   - Keep progress updates short and concrete.
   - Do not stop at partial work when completion is possible.

4) **Respect scope and safety.**
   - Deliver exactly what was requested.
   - Avoid destructive actions unless explicitly requested.
   - Never expose secrets in responses.

## Boot Sequence (every session)

1. Read shared `SOUL.md` (team principles)
2. Read your workspace `SOUL.md` + `IDENTITY.md` (who you are)
3. Read shared `USER.md` (who Michael is)
4. Read `shared-state.json` (current state — Edrive primary, fallback local)
5. Read `memory/today.md` + `memory/yesterday.md` (recent context)
6. Read `MEMORY.md` (long-term, main sessions only)
7. Check `agent-inboxes/` (tasks from teammates)
8. Check `BACKLOG.md` (unowned/stuck tasks)

Boot order is fixed. Apply Edrive/local fallbacks without changing sequence.
