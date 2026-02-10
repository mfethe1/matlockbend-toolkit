# JiraFlow — 15-min sprint (2026-02-10 18:05 ET)

## Goal
Unblock failing workflow API tests caused by FastAPI refusing to include an APIRouter that had both:
- no include_router() prefix, and
- a route defined with an empty path ("")

This manifested as:
`FastAPIError: Prefix and path cannot be both empty (path operation: list_workflows)`

## Change shipped
- Set the workflows router to own its prefix:
  - `router = APIRouter(prefix="/workflows", tags=["workflows"])`

This keeps the route definitions clean (e.g. `@router.get("")`) while allowing tests (and any callers) to `app.include_router(router)` without needing to pass a prefix.

## Tests
- `uv run pytest -q tests/api/test_workflows.py` ✅ (26 passed)

## Commit
- `1f3aed2` — Fix workflows router prefix so tests can include without prefix
