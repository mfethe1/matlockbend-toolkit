.PHONY: help dev test lint format typecheck clean

# Default to python3 because many macOS installs no longer ship a `python` shim.
# Override like: make PYTHON=.venv/bin/python test
PYTHON ?= python3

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

clean: ## Remove caches/build artifacts
	rm -rf .pytest_cache .ruff_cache .mypy_cache htmlcov .coverage build dist *.egg-info
	find . -name '__pycache__' -type d -prune -exec rm -rf {} +
