# JiraFlow Sprint - 2026-02-10 13:14

## Task
**config: allow comma-separated ALLOWED_ORIGINS**

## Problem
- `ALLOWED_ORIGINS` env var parsing failed when operators used plain comma-separated strings (e.g., `http://a.com,http://b.com`)
- pydantic-settings tried to JSON-decode the value, causing `JSONDecodeError`
- Empty entries from trailing commas or templating (e.g., `http://a.com,,http://b.com`) weren't filtered

## Solution
1. Added `env_parse_delimiter=","` to `SettingsConfigDict` for convenient comma-separated env vars
2. Added `enable_decoding=False` to avoid JSON parsing errors on list fields
3. Enhanced `parse_origins` validator to filter empty entries after splitting

## Files Changed
- `src/jiraflow/core/config.py` - Updated Settings model_config and parse_origins validator
- `tests/core/test_config_allowed_origins.py` - New test file (2 tests)

## Tests
✅ 2 passed (test_allowed_origins_filters_empty_entries, test_allowed_origins_list_filters_empty_entries)

## Commit
`43c91e0` - config: allow comma-separated ALLOWED_ORIGINS

## Notes
- Git operations on SMB mount are extremely slow; cloned repo locally for commits
- Local clone at `/Users/mfethe/openclaw-shared/workspace/jira_agent_local`
- Need to push changes back to origin when network allows

## Time
~14 minutes (SMB latency ate most of it)
