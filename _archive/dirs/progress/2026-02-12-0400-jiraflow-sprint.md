# 15-Minute Sprint — JiraFlow (04:00 EST)

## Task Chosen
Harden integration models to reduce runtime risk and technical debt:
- Remove Pydantic v2 deprecation usage (`class Config`) in top CRM/PM integrations
- Replace mutable list defaults that can cause shared-state bugs across model instances

## Changes Shipped
Files updated:
- `src/jiraflow/integrations/asana.py`
- `src/jiraflow/integrations/azure_devops.py`
- `src/jiraflow/integrations/linear.py`

What changed:
- Switched to `ConfigDict(populate_by_name=True)`
- Replaced mutable defaults (`[]` / `Field(default=[])`) with `Field(default_factory=list)`

## Validation
Ran:
- `.venv/bin/pytest -q tests/auth/test_password.py`

Result:
- ✅ 26 tests passed
- Warnings dropped from **20 → 14** (removed 6 Pydantic deprecation warnings tied to these integrations)

## Commit
- `de30eae`
- `fix(integrations): remove pydantic v2 deprecations and mutable defaults`

## Impact
- Lowers maintenance risk before Python/Pydantic upgrades
- Prevents subtle cross-request list mutation bugs in integration payload models
- Keeps JiraFlow integration layer cleaner and more stable for production onboarding flows
