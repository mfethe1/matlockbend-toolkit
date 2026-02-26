# 15-Minute Coding Sprint — JiraFlow (2026-02-12 17:00 ET)

## Goal
Add a visible **Feedback** affordance in the JiraFlow UI so prospects/users can quickly report issues during onboarding (quick win from `LAUNCH_PLAN.md`).

## Change
- Added a fixed bottom-right **Feedback** button (mailto link) across the app.
- Includes the current route path in the email body to help triage reports.

## Files
- `frontend/components/feedback-button.tsx` (new)
- `frontend/app/layout.tsx` (import + render)

## Tests
- `npm run lint` could not be executed on this machine because `next` is not available (node_modules not installed in this repo checkout).

## Commit
- `2cd5d55` — `frontend: add persistent Feedback button`

## Next (if/when we have deps installed)
- Run `npm ci` in `frontend/` and verify `npm run lint` + `npm run build`.
- Switch `support@jiraflow.ai` to the preferred support alias (or wire to an in-app feedback modal + API endpoint).
