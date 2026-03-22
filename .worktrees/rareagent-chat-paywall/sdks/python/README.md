# JiraFlow Python SDK

Official Python SDK for the JiraFlow API.

## Installation

```bash
pip install jiraflow-sdk
```

## Quick Start

```python
from jiraflow import JiraFlowClient

# Initialize the client
client = JiraFlowClient(api_key="your-api-key")

# Triage a ticket
result = client.triage.analyze("PROJ-123")
print(f"Score: {result.overall_score}")
print(f"Complexity: {result.complexity_level}")
print(f"Automation Ready: {result.is_automation_ready}")

# Dispatch an AI agent
run = client.agents.dispatch("PROJ-123")
print(f"Agent run started: {run.id}")

# Check agent status
status = client.agents.get(run.id)
print(f"Status: {status.status}")
if status.pr_url:
    print(f"PR created: {status.pr_url}")
```

## Features

### Triage API

```python
# Analyze a single ticket
result = client.triage.analyze("PROJ-123")

# With custom summary/description
result = client.triage.analyze(
    "PROJ-123",
    summary="Fix login bug",
    description="Users can't log in with SSO"
)

# Batch triage
job = client.triage.batch(
    limit=100,
    concurrency=5,
    dry_run=False
)
print(f"Job ID: {job.job_id}")
```

### Agents API

```python
# Dispatch an agent
run = client.agents.dispatch("PROJ-123", force=True)

# List runs
runs = client.agents.list(status="running")

# Get run details
run = client.agents.get("run-id")

# Cancel a run
client.agents.cancel("run-id")
```

### Tickets API

```python
# Get a ticket
ticket = client.tickets.get("PROJ-123")

# List tickets
tickets = client.tickets.list(
    status="open",
    priority="high",
    limit=50
)

# Update a ticket
ticket = client.tickets.update(
    "PROJ-123",
    status="in_progress",
    assignee="user@example.com"
)
```

## Error Handling

```python
from jiraflow import (
    JiraFlowClient,
    AuthenticationError,
    RateLimitError,
    ValidationError,
    NotFoundError,
)

try:
    result = client.triage.analyze("PROJ-123")
except AuthenticationError:
    print("Invalid API key")
except RateLimitError as e:
    print(f"Rate limited. Retry after {e.retry_after} seconds")
except ValidationError as e:
    print(f"Invalid request: {e.message}")
except NotFoundError:
    print("Ticket not found")
```

## Context Manager

```python
with JiraFlowClient(api_key="your-api-key") as client:
    result = client.triage.analyze("PROJ-123")
# Client is automatically closed
```

## Configuration

```python
client = JiraFlowClient(
    api_key="your-api-key",
    base_url="https://api.jiraflow.dev",  # Custom API URL
    timeout=120.0,  # Request timeout in seconds
)
```

## License

MIT
