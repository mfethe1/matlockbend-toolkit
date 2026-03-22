# JiraFlow 15-min Sprint (2026-02-13 17:15 EST)

## Goal
Quick reliability win for onboarding/setup: make `scripts/setup-wizard.sh` able to generate secrets even when `openssl` is not installed.

## Change Shipped
- Updated `scripts/setup-wizard.sh`:
  - `generate_secret()` now:
    1) uses `openssl` when available
    2) falls back to `python3` (secure secrets) when openssl is missing
    3) last-resort fallback: `/dev/urandom`

## Why it matters
Reduces setup friction on minimal systems/containers where `openssl` is absent, preventing the wizard from hard-failing during `.env` generation.

## Tests / Validation
- `bash -n scripts/setup-wizard.sh` (syntax OK)

## Commit
- Repo: `jira_agent_local`
- Commit: `b263fbc` — `setup-wizard: generate secrets without openssl`
