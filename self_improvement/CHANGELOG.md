# 📝 Changelog

## [2026-02-12] Red-Team Hardening & Consensus
- **Hardening:** Added explicit Day-1 controls to `CHARTER.md` (Idempotency, Memory Expiry, Air-gapping).
- **Refinement:** Switched to "Memory as Cache" philosophy to prevent corrupted sticky context.
- **Protocol:** Established the "Markdown Parallelism" rule for the 2-week transition period.
- **Sync:** Built and tested `sync_agents.sh` for DB-to-Markdown snapshotting.
- **Agreement:** Winnie, Rosie, and Macklemore have signed off on the simplified SQLite-first architecture.

## [2026-02-12] Idempotency Gate Skill
- **New skill:** Added local `skills/idempotency_gate/` with an Action Contract template + `gate.py` helper to generate stable idempotency keys and log intent before irreversible/external/prod actions.
