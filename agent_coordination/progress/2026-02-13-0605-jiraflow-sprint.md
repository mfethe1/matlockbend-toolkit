# JiraFlow 15-min sprint — 2026-02-13 06:05 (America/Indianapolis)

## Goal
Unblock test suite errors caused by missing `mocker` fixture.

## Change shipped
- Added **pytest-mock** to dev dependencies:
  - `pyproject.toml` (both `[project.optional-dependencies].dev` and `[dependency-groups].dev`)
  - `uv.lock` updated

## Verification
- `uv sync --group dev`
- Ran a representative test that previously required `mocker`:
  - `uv run pytest -q tests/billing/test_promotions.py::TestStripeIntegration::test_create_stripe_coupon_percent` ✅

## Commit
- `test: add pytest-mock to dev deps`
- SHA: `aea58b8`

## Notes / Follow-ups
- Full suite still has other failures/errors (workflow router prefix issue; billing settings validation; checkout session expectation). Address in later sprints.
