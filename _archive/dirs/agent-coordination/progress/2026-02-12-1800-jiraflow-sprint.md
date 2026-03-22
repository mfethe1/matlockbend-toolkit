# 2026-02-12 18:00 — JiraFlow — 15-min Coding Sprint

## Goal
Unblock contributors by fixing a corrupted `README.md` (contained NUL bytes), which was causing tools like `ripgrep` to treat it as binary and skip matches.

## Change shipped
- Removed NUL bytes from `jira_agent_local/README.md` (28 bytes stripped) so it is valid UTF-8 text again.
- Verified `file README.md` now reports `Unicode text, UTF-8 text` and content is searchable.

## Tests
- `make test-fast` (via `uv run pytest ...`) — PASS

## Commit
- `5676d86` — Fix corrupted README null bytes
