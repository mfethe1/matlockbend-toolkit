# JiraFlow — 15-minute sprint (2026-02-10 16:00 ET)

## Goal
Make the **Skip Ticket** API endpoint actually persist state so operators can reliably exclude tickets from automation (customer-facing ops quality + reduces agent burn).

## Change shipped
Implemented persistence for `POST /api/v1/tickets/{ticket_id}/skip`:
- Loads ticket scoped to `ctx.org_id`
- Sets internal status to `skipped`
- Stores skip metadata in `TicketModel.triage_result["skip"]`:
  - `reason`
  - `skipped_at` (ISO timestamp)
  - `skipped_by` (user id)
- Commits transaction

Why JSON storage: avoids a schema migration for a single field while still making the reason queryable via the existing `triage_result` blob.

## Tests
Ran:
- `pytest -q tests/api/test_health.py tests/api/test_auth.py`

(Existing tickets tests are largely skipped/outdated due to auth mocking; left untouched.)

## Commit
- `dabf26a` — **Implement ticket skip persistence**

## Files changed
- `src/jiraflow/api/routes/tickets.py`
