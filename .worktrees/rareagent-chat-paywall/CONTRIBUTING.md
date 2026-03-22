# Contributing to JiraFlow Agent

Thank you for your interest in contributing to JiraFlow Agent! This document provides guidelines and instructions for contributing.

## Table of Contents

1. [Code of Conduct](#code-of-conduct)
2. [Getting Started](#getting-started)
3. [Development Workflow](#development-workflow)
4. [Code Standards](#code-standards)
5. [Testing](#testing)
6. [Pull Request Process](#pull-request-process)
7. [Issue Guidelines](#issue-guidelines)

---

## Code of Conduct

This project follows the [Contributor Covenant Code of Conduct](https://www.contributor-covenant.org/version/2/1/code_of_conduct/). By participating, you are expected to uphold this code.

---

## Getting Started

### Prerequisites

- Python 3.11+
- PostgreSQL 15+
- Redis 7+
- Git

### Setup

1. Fork the repository
2. Clone your fork:
   ```bash
   git clone https://github.com/YOUR-USERNAME/jiraflow-agent.git
   cd jiraflow-agent
   ```

3. Add upstream remote:
   ```bash
   git remote add upstream https://github.com/jiraflow/jiraflow-agent.git
   ```

4. Install dependencies (recommended: `uv`):

   **Option A (recommended): `uv`**
   ```bash
   # Install all runtime deps + dev deps into a local .venv
   uv sync --extra dev
   
   # Run commands inside the environment without activating it
   uv run python -m pytest
   ```

   **Option B: `venv` + pip**
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/macOS
   venv\Scripts\activate     # Windows

   pip install -e ".[dev]"
   ```

6. Install pre-commit hooks:
   ```bash
   pre-commit install
   ```

7. Copy environment file:
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

---

## Development Workflow

### Branch Naming

Use descriptive branch names:

| Type | Format | Example |
|------|--------|---------|
| Feature | `feature/description` | `feature/add-gitlab-support` |
| Bug fix | `fix/description` | `fix/jwt-expiration-bug` |
| Docs | `docs/description` | `docs/api-reference` |
| Refactor | `refactor/description` | `refactor/triage-engine` |

### Commit Messages

Follow [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<scope>): <description>

[optional body]

[optional footer(s)]
```

**Types:**
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation
- `style`: Formatting
- `refactor`: Code restructuring
- `test`: Adding tests
- `chore`: Maintenance

**Examples:**
```
feat(triage): add complexity scoring factor

Adds a new scoring factor that analyzes ticket complexity
based on code scope and dependencies.

Closes #123
```

```
fix(auth): handle expired refresh tokens correctly

Previously, expired refresh tokens would cause a 500 error.
Now they properly return 401 with a clear message.
```

---

## Code Standards

### Python Style

We use [Ruff](https://docs.astral.sh/ruff/) for linting and formatting:

```bash
# Check for issues
ruff check src tests

# Auto-fix issues
ruff check --fix src tests

# Format code
ruff format src tests
```

### Type Hints

All code must have type hints:

```python
# Good
def process_ticket(ticket_id: str, options: dict[str, Any]) -> TriageResult:
    ...

# Bad
def process_ticket(ticket_id, options):
    ...
```

Run type checking:
```bash
mypy src
```

### Docstrings

Use Google-style docstrings:

```python
def calculate_score(ticket: Ticket, config: TriageConfig) -> int:
    """Calculate automation readiness score for a ticket.

    Analyzes the ticket using multiple factors including description
    quality, acceptance criteria, and historical success rates.

    Args:
        ticket: The ticket to analyze.
        config: Triage configuration with weights and thresholds.

    Returns:
        An integer score from 0-100 indicating automation readiness.

    Raises:
        ValueError: If ticket is missing required fields.
    """
```

### Import Order

Imports are automatically sorted by Ruff:

```python
# Standard library
import os
from datetime import datetime

# Third-party
import httpx
from fastapi import APIRouter

# Local
from jiraflow.core.config import settings
from jiraflow.triage.models import TriageResult
```

---

## Testing

### Running Tests

```bash
# If you used uv (recommended)
uv run -m pytest

# Run with coverage
uv run -m pytest --cov=src --cov-report=html

# Run specific test file
uv run -m pytest tests/auth/test_jwt.py

# Run specific test
uv run -m pytest tests/auth/test_jwt.py::TestAccessToken::test_create_access_token_valid

# Run with verbose output
uv run -m pytest -v

# Run matching tests
uv run -m pytest -k "triage"
```

(If you prefer `venv` + pip, activate your venv and replace `uv run -m` with `python -m`.)

### Writing Tests

Follow these guidelines:

1. **Use descriptive test names:**
   ```python
   def test_triage_high_score_low_risk_recommends_auto(self):
       ...
   ```

2. **One assertion per test when possible:**
   ```python
   def test_password_hash_uses_argon2(self):
       hashed = hash_password("test")
       assert hashed.startswith("$argon2id$")
   ```

3. **Use fixtures for common setup:**
   ```python
   @pytest.fixture
   def sample_ticket(self):
       return TicketInput(
           ticket_id="TEST-123",
           title="Fix bug",
           description="Description here",
       )
   ```

4. **Mock external services:**
   ```python
   @pytest.mark.asyncio
   async def test_jira_get_issue(self, mock_jira_client):
       mock_jira_client.get_issue.return_value = {...}
       result = await service.get_issue("TEST-123")
       assert result["key"] == "TEST-123"
   ```

### Test Structure

```
tests/
├── conftest.py           # Shared fixtures
├── auth/
│   ├── test_jwt.py
│   ├── test_password.py
│   └── test_sso.py
├── triage/
│   ├── test_engine.py
│   └── test_models.py
├── integrations/
│   ├── test_jira.py
│   └── test_github.py
└── api/
    ├── test_health.py
    ├── test_auth.py
    └── test_triage.py
```

---

## Pull Request Process

### Before Submitting

1. **Sync with upstream:**
   ```bash
   git fetch upstream
   git rebase upstream/main
   ```

2. **Run all checks:**
   ```bash
   # Lint
   ruff check src tests

   # Type check
   mypy src

   # Tests
   pytest

   # Format
   ruff format src tests
   ```

3. **Update documentation** if needed

### Pull Request Template

```markdown
## Description
Brief description of changes.

## Type of Change
- [ ] Bug fix (non-breaking change fixing an issue)
- [ ] New feature (non-breaking change adding functionality)
- [ ] Breaking change (fix or feature causing existing functionality to change)
- [ ] Documentation update

## Testing
Describe testing performed.

## Checklist
- [ ] Code follows project style guidelines
- [ ] Self-review completed
- [ ] Documentation updated
- [ ] Tests added/updated
- [ ] All tests passing
```

### Review Process

1. Automated checks must pass
2. At least one maintainer approval required
3. All review comments addressed
4. Squash merge into main

---

## Issue Guidelines

### Bug Reports

Include:
- Clear title and description
- Steps to reproduce
- Expected vs actual behavior
- Environment details (Python version, OS)
- Error messages/stack traces

### Feature Requests

Include:
- Problem description
- Proposed solution
- Alternative solutions considered
- Additional context

### Labels

| Label | Description |
|-------|-------------|
| `bug` | Something isn't working |
| `enhancement` | New feature request |
| `documentation` | Documentation improvements |
| `good first issue` | Good for newcomers |
| `help wanted` | Extra attention needed |
| `priority: high` | High priority |

---

## Questions?

- Open a [GitHub Discussion](https://github.com/jiraflow/jiraflow-agent/discussions)
- Email: dev@jiraflow.io

Thank you for contributing!
