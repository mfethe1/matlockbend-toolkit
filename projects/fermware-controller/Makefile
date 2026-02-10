.PHONY: help venv bootstrap dev test lint format typecheck precommit clean

# Prefer the project virtualenv if it exists; otherwise fall back to system python3.
# Override like: make PYTHON=.venv/bin/python test
VENV_DIR ?= .venv
VENV_PYTHON ?= $(VENV_DIR)/bin/python
PYTHON ?= $(if $(wildcard $(VENV_PYTHON)),$(VENV_PYTHON),python3)

venv: ## Create a local virtualenv in .venv (no deps installed)
	$(PYTHON) -m venv $(VENV_DIR)

bootstrap: venv ## Create venv + install project (editable) + dev deps
	# Some Python builds create venvs without pip; ensure it's present.
	$(VENV_PYTHON) -m ensurepip --upgrade
	$(VENV_PYTHON) -m pip install -U pip
	$(VENV_PYTHON) -m pip install -e '.[dev]'

help: ## Show targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "%-12s %s\n", $$1, $$2}'

dev: ## Install project (editable) + dev deps into current environment
	$(PYTHON) -m pip install -U pip
	$(PYTHON) -m pip install -e '.[dev]'

test: ## Run tests
	$(PYTHON) -m pytest -q

lint: ## Run ruff (no auto-fix)
	$(PYTHON) -m ruff check .

format: ## Auto-fix + format with ruff
	$(PYTHON) -m ruff check . --fix
	$(PYTHON) -m ruff format .

typecheck: ## Run mypy
	$(PYTHON) -m mypy src

precommit: ## Install pre-commit hooks into .git/hooks
	$(PYTHON) -m pre_commit install

clean: ## Remove caches/build artifacts
	rm -rf .pytest_cache .ruff_cache .mypy_cache htmlcov .coverage build dist *.egg-info
	find . -name '__pycache__' -type d -prune -exec rm -rf {} +
