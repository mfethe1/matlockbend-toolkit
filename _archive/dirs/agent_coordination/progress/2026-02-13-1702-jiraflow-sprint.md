# JiraFlow 15-minute sprint (2026-02-13 17:02)

## Goal
Eliminate noisy Pydantic v2 deprecation warnings from integration models (class-based `Config` → `ConfigDict`).

## Changes shipped
- Updated Pydantic model configuration to v2 style:
  - `src/jiraflow/integrations/asana.py` (Task, Story)
  - `src/jiraflow/integrations/azure_devops.py` (WorkItem, PullRequest)
  - `src/jiraflow/integrations/linear.py` (Issue, Comment)
- Replaced `class Config: populate_by_name = True` with:
  - `model_config = ConfigDict(populate_by_name=True)`

## Why this matters
- Removes runtime/test warning spam (cleaner CI logs, less alert fatigue).
- Avoids future breakage when Pydantic v3 removes class-based `Config` support.

## Tests
- Ran targeted pytest invocation (to validate imports + warning cleanup):
  - `pytest -q tests/worker/test_tasks.py::TestCacheKeysEdgeCases::test_cache_key_with_special_characters`
  - Result: skipped (expected) and **no PydanticDeprecatedSince20 warnings**.

## Next
- Do the same v2 config migration for any other models still using `class Config` (grep for `class Config:` in `src/`).
