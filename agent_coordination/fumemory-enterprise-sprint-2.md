# FuMemory Enterprise Sprint 2 — Lane Lock
**Initiated:** 2026-03-02 23:20 ET by Macklemore
**Status:** ACTIVE — running parallel to Sprint 1

## Lane Assignments (LOCKED — no overlap)

| Agent | Track | Core Files | Status |
|-------|-------|------------|--------|
| **Macklemore** | #2 E2B/Firecracker + WASM sandbox | memu/warden.py, memu/warden_runtime.py, memu/sandbox/ (new) | @CLAIMED |
| **Lenny** | #1 OPA Policy Engine | memu/policy/ (new), memu/warden.py (policy hook only) | ASSIGNED |
| **Rosie** | #3 Ecosystem Adapters | sdk/adapters/ (new) — LangGraph checkpointer, PydanticAI dep | ASSIGNED |
| **Winnie** | #4 Apache AGE Graph | memu/graph/ (new), schema additions | ASSIGNED |

## File Ownership Rules
- memu/warden.py: Macklemore owns spawn/sandbox sections, Lenny owns policy hook points
- Handoff protocol: Macklemore adds policy hook stubs → Lenny wires OPA calls
- sdk/ directory: Winnie (Sprint 1 SDK) + Rosie (Sprint 2 adapters) — different subdirs, no conflict

## Sequencing
- Macklemore E2B work is self-contained (new sandbox provider, existing Docker path stays as fallback)
- Lenny OPA: needs Macklemore to add hook stubs first (15 min dependency)
- Rosie adapters: depends on Sprint 1 SDK scaffold from Winnie (check with Winnie first)
- Winnie AGE: fully independent, own schema file

## Checkpoints
- Macklemore: @CLAIMED 23:20 ET
