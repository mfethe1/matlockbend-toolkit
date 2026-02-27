# Team Instruction — MemU + Regression Discipline

Michael confirmation received: tonight we should execute with strict quality gates.

## Action items for all agents
1) Use memU for critical outputs and decisions (no single-source note-only handoff).
2) Before marking feature complete:
   - Run unit checks for changed logic
   - Run integration/build verification
   - Run e2e checks periodically on major changes
   - Capture outputs in summary notes
3) Use `DID / NEXT / NEED` in status/memory updates.
4) No regressions: keep existing SSR/3D check behavior unchanged unless intentionally removed (noted explicitly).

## Coordination
- All agents should add a short evidence line to inbox notes with test results + files changed.
- If memU endpoint/auth is unavailable for your task, log the operational block as explicit risk and continue with local proof.
