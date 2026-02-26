# JiraFlow — 15-min sprint (2026-02-12 18:15 ET)

## Goal
Make the in-app **Feedback** mailto destination configurable (so we can switch to a shared support alias without code changes).

## Changes shipped
- Added `buildFeedbackMailto()` helper in `frontend/lib/feedback/mailto.ts`
  - Uses `process.env.NEXT_PUBLIC_SUPPORT_EMAIL` when set
  - Falls back to `support@jiraflow.ai`
- Updated `frontend/components/feedback-button.tsx` to use the helper
- Added a small Jest unit test: `frontend/lib/feedback/mailto.test.ts`

## How to configure
Set:
- `NEXT_PUBLIC_SUPPORT_EMAIL=support@<your-domain>`

## Tests
Attempted to run frontend Jest tests, but `node_modules` are not installed locally in this checkout, so `jest` / `next/jest` were unavailable.

## Commit
- `frontend: make feedback email configurable` (1ef863e)
