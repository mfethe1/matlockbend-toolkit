# JiraFlow 15-min sprint (2026-02-12 20:35 ET)

## Goal
Stop committing Playwright HTML report artifacts to the repo (noise + potential size bloat).

## Changes shipped
- Added Playwright artifact directories to root `.gitignore`:
  - `playwright-report/`, `test-results/`
  - `frontend/playwright-report/`, `frontend/test-results/`
- Removed already-tracked Playwright report files from git history (kept locally on disk):
  - `frontend/playwright-report/index.html`
  - `frontend/playwright-report/results.json`

## Tests
- `npm -C frontend run lint` failed because `next` is not installed in this environment (`sh: next: command not found`).
  - Action: run after `npm install`/`pnpm install` in `frontend/`.

## Notes
This should prevent future accidental commits of Playwright reports and keep PR diffs clean.
