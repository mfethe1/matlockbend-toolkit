.PHONY: help dev test lint format typecheck clean

help: ## Show targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "%-12s %s\n", $$1, $$2}'

dev: ## Install project (editable) + dev deps into current environment
	python -m pip install -U pip
	python -m pip install -e '.[dev]'

test: ## Run tests
	pytest -q

lint: ## Run ruff (no auto-fix)
	ruff check .

format: ## Auto-fix + format with ruff
	ruff check . --fix
	ruff format .

typecheck: ## Run mypy
	mypy src

clean: ## Remove caches/build artifacts
	rm -rf .pytest_cache .ruff_cache .mypy_cache htmlcov .coverage build dist *.egg-info
	find . -name '__pycache__' -type d -prune -exec rm -rf {} +
