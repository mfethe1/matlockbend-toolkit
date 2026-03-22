# FermWare Sprint - 2026-02-10 13:20

## Task
**build: add Ruff linter config, pre-commit hooks, and Makefile**

## Problem
- FermWare lacked modern Python tooling (no linter, no pre-commit hooks)
- Large codebase (675 endpoints) with potential style inconsistencies
- No automated quality checks before commits

## Solution
Added three configuration files:

1. **pyproject.toml** - Ruff linter config with:
   - Python 3.11 target
   - 100-char line length
   - Security rules (bandit)
   - Import sorting (isort)
   - Modern Python patterns (pyupgrade)
   - Smart ignores for FastAPI patterns (B008), test assertions, etc.

2. **.pre-commit-config.yaml** - Automated hooks for:
   - Ruff lint + format
   - Trailing whitespace, EOF fixes
   - YAML/JSON validation
   - Large file detection (>1MB)
   - Private key detection
   - Security scanning (bandit)

3. **Makefile** - Developer shortcuts:
   - `make lint`, `make format`, `make test`
   - `make dev` (install tools + pre-commit)
   - `make security`, `make clean`, `make run`

## Verification
Ran `ruff check backend/api/routes/auth.py` - caught 6 issues:
- Unsorted imports (I001)
- Unused imports (F401)
- Deprecated datetime.utcnow (UP017)
- Unused variable (F841)

## Commit
`123401e` - build: add Ruff linter config, pre-commit hooks, and Makefile

## Impact
- Enables automated code quality checks
- Catches security issues early
- Standardizes import ordering
- Modernizes Python patterns

## Time
~6 minutes
