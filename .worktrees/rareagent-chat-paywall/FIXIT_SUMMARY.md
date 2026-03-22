# JIRAFLOW FIXIT (P0) – Summary

## 1) Reliability: Fix undefined vars in GitHub webhook worker tasks

### `process_github_pr_merged`
- **Bug:** referenced `org` without defining it.
- **Fix:** resolve `OrganizationModel` from the DB using `agent_task.organization_id`, then read `org.settings` for the optional Jira sync gate.
- **Why:** prevents runtime `NameError` and keeps Jira transition behavior tied to the correct org.

### `process_github_check_run`
- **Bug:** referenced `check_name` without defining it.
- **Fix:** add `check_name: str | None = None` to the task signature and pass it from the webhook payload (`check_run.name`). Fallback to `"unknown"` if missing.
- **Why:** prevents runtime `NameError` and ensures notifications include the CI check name.

### Tests
- Added regression tests covering both paths:
  - PR merged task updates `AgentTaskModel` and no longer crashes on missing `org`.
  - Check run task passes the check name through to `_notify_check_failure`.

## 2) Cost/Consistency: Route LLM calls through the central model/router

- **Change:** `run_autonomous_agent` no longer instantiates `anthropic.AsyncAnthropic(...)` directly.
- **New path:** uses `jiraflow.ai.models.AnthropicCompatClient` which routes `messages.create(...)` through the shared `model_manager`.
- **Added:** task-based model profiles (`AITaskProfile`: triage/classify/summarize/codegen) with sensible defaults and Settings-aware overrides.
- **Improvement:** `AIModelManager.complete(...)` now supports a `model_override` string so newer provider model names (e.g. settings-based Claude model strings) can be sent verbatim.

## 3) Performance: Indexes on hot paths

- Added ORM indexes for webhook/task lookups:
  - `agent_tasks.pr_number`
  - `agent_tasks.organization_id`
  - `agent_tasks.ticket_id`
- Added Alembic migration `20260201_add_agent_task_indexes.py` which:
  - Creates the above indexes
  - **Merges the existing dual-head Alembic branches** by using a tuple `down_revision`.
- Added a unit test asserting index presence via SQLAlchemy inspection (metadata-driven table creation in tests).
