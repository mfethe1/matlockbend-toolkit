# JiraFlow 15-min Sprint — 2026-02-13 16:45 (ET)

## Goal
Re-enable meaningful test coverage for the Tickets list endpoint (previously skipped due to outdated auth mocks).

## What changed
- Updated `tests/api/test_tickets.py` `TestTicketsList` to:
  - Use real `require_permission` auth via JWT scopes (`ticket:read`) + `org_id`
  - Use real DB fixtures (`db_session`) to create `OrganizationModel` + `TicketModel` rows
  - Assert response shape for `/api/v1/tickets` pagination + status filtering
- Removed brittle mocks of a non-existent `get_current_user_with_org`.

## Tests
- `uv run pytest -q tests/api/test_tickets.py::TestTicketsList`

## Commit
- `tests(tickets): re-enable list endpoint coverage with real auth+db fixtures` (15f9b3b)

## Notes / Follow-ups
- Many other ticket endpoint tests remain skipped for the same historical auth-mock reason; next sprint can migrate `GET /tickets/{id}` similarly.
