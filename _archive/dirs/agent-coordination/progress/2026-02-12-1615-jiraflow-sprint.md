# JiraFlow 15-min Sprint (2026-02-12 16:15 ET)

## Goal
Fix TypeScript model field generation so `nullable` fields are represented correctly (nullable != optional).

## Change
- Updated `CodeGenerator._generate_typescript_fields`:
  - `nullable=True` now generates a union type (`T | null`) instead of marking the field optional.
  - Optionality is now controlled only by `required`.

## Tests
- Added unit tests covering:
  - nullable-but-required field (`email: string | null;`)
  - optional field (`nickname?: string;`)
- Ran:
  - `uv run pytest tests/maintenance/test_codegen_typescript_fields.py -q`

## Commit
- `520f737` — Fix TypeScript nullable field generation
