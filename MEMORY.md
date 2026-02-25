# MEMORY.md — Synthesized Patterns (Private Chats Only)

- Mike prefers concise, execution-first updates with proof of completion.
- Prioritize customer/revenue-impacting work before polish.
- Escalate only for irreversible, high-blast-radius decisions.
- In groups, share directional/safe summaries; keep sensitive details private.
- Operational rules live in `AGENTS.md`; do not duplicate them here.
- Personal contact details (if stored) belong here only and must not be loaded in group contexts.

## Weekly Synthesis 2026-02-25

## Personal Preferences
- `xcodegen generate` → `xcodebuild build` → `xcrun devicectl device install app` pipeline works fully from CLI (Source: 2026-02-17.md)
- App installed on device `00008130-000204242281001C` (Source: 2026-02-17.md)
- Note: replaces old OpenClaw Node app since same bundle ID (Source: 2026-02-17.md)
- Still TODO: Add Gateway setup UI, wire Siri intents, test multi-gateway connections (Source: 2026-02-17.md)
- Built `scripts/memu-migrate.py`: chunks markdown → auto-tags → embeds → stores in memU (Source: 2026-02-17.md)
- 71 chunks identified across 5 daily log files (Feb 11-15) (Source: 2026-02-17.md)
- 35/71 chunks uploaded from Feb 15 logs (Source: 2026-02-17.md)
- **BLOCKER: Vector space mismatch** — existing memU entries use OpenAI embeddings (1536-dim), Gemini embeddings (also 1536) are incompatible for cosine similarity (Source: 2026-02-17.md)

## Operational Lessons
- Fixed signing: set `DEVELOPMENT_TEAM: L84245UTHP`, used bundle ID `ai.openclaw.node` (reused existing provisioning profile) (Source: 2026-02-17.md)
