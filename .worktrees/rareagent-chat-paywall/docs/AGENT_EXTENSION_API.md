# Agent Extension API

JiraFlow's plugin architecture enables external AI agents to extend functionality without modifying core code.

## Overview

The Agent Extension API provides standardized interfaces for:

1. **Custom Triage Rules** - Add custom scoring logic
2. **PR Generation Templates** - Customize code style and patterns
3. **Notification Hooks** - Subscribe to JiraFlow events
4. **Custom Actions** - Register new automation actions

## Quick Start

```python
from jiraflow.plugins import Plugin, register_plugin
from jiraflow.plugins.triage import TriageRulePlugin
from jiraflow.plugins.codegen import CodegenTemplatePlugin

# Create a simple triage rule plugin
class SecurityTriagePlugin(TriageRulePlugin):
    """Prioritize security-related tickets."""
    
    name = "security-priority"
    version = "1.0.0"
    
    async def score(self, ticket: Ticket) -> TriageScore:
        keywords = ["security", "vulnerability", "CVE", "auth", "injection"]
        
        text = f"{ticket.title} {ticket.description}".lower()
        matches = sum(1 for kw in keywords if kw in text)
        
        return TriageScore(
            priority_boost=matches * 10,
            tags=["security"] if matches > 0 else [],
            confidence=0.8 if matches > 0 else 0.5,
        )

# Register the plugin
register_plugin(SecurityTriagePlugin())
```

## Plugin Types

### 1. Triage Rule Plugins

Extend the triage engine with custom scoring logic.

```python
from jiraflow.plugins.triage import TriageRulePlugin, TriageScore
from jiraflow.triage.models import Ticket, TriageResult

class CustomTriageRule(TriageRulePlugin):
    """Base class for custom triage rules."""
    
    # Required metadata
    name: str = "custom-rule"
    version: str = "1.0.0"
    
    # Optional: Rule weight (0.0 - 1.0)
    weight: float = 1.0
    
    # Optional: Run order (lower = earlier)
    priority: int = 100
    
    async def score(self, ticket: Ticket) -> TriageScore:
        """
        Calculate a triage score for the ticket.
        
        Args:
            ticket: The ticket to score
            
        Returns:
            TriageScore with priority adjustments and metadata
        """
        raise NotImplementedError
    
    async def should_run(self, ticket: Ticket) -> bool:
        """
        Optional: Determine if this rule applies to the ticket.
        Default: Always run.
        """
        return True
```

#### TriageScore Model

```python
from pydantic import BaseModel

class TriageScore(BaseModel):
    """Score returned by triage rules."""
    
    # Priority adjustment (-100 to +100)
    priority_boost: int = 0
    
    # Tags to add to ticket
    tags: list[str] = []
    
    # Confidence in this score (0.0 - 1.0)
    confidence: float = 0.5
    
    # Optional: Suggested assignee
    suggested_assignee: str | None = None
    
    # Optional: Custom metadata
    metadata: dict[str, Any] = {}
```

#### Example: SLA-Based Triage

```python
from datetime import datetime, timezone
from jiraflow.plugins.triage import TriageRulePlugin, TriageScore

class SLATriagePlugin(TriageRulePlugin):
    """Boost priority for tickets approaching SLA deadline."""
    
    name = "sla-priority"
    version = "1.0.0"
    priority = 50  # Run early
    
    async def score(self, ticket: Ticket) -> TriageScore:
        if not ticket.sla_deadline:
            return TriageScore()
        
        now = datetime.now(timezone.utc)
        hours_remaining = (ticket.sla_deadline - now).total_seconds() / 3600
        
        if hours_remaining < 2:
            return TriageScore(
                priority_boost=50,
                tags=["sla-critical"],
                confidence=0.95,
            )
        elif hours_remaining < 8:
            return TriageScore(
                priority_boost=25,
                tags=["sla-warning"],
                confidence=0.9,
            )
        
        return TriageScore()
```

### 2. PR Generation Template Plugins

Customize code generation style and patterns.

```python
from jiraflow.plugins.codegen import CodegenTemplatePlugin, CodegenContext

class CustomCodegenTemplate(CodegenTemplatePlugin):
    """Base class for code generation templates."""
    
    name: str = "custom-template"
    version: str = "1.0.0"
    
    # Languages this template supports
    languages: list[str] = ["python"]
    
    async def generate_file_header(self, context: CodegenContext) -> str:
        """Generate file header/imports."""
        raise NotImplementedError
    
    async def generate_function(
        self, 
        context: CodegenContext,
        function_name: str,
        params: list[str],
        return_type: str,
    ) -> str:
        """Generate a function skeleton."""
        raise NotImplementedError
    
    async def generate_class(
        self,
        context: CodegenContext,
        class_name: str,
        base_classes: list[str],
    ) -> str:
        """Generate a class skeleton."""
        raise NotImplementedError
    
    async def generate_test(
        self,
        context: CodegenContext,
        target_function: str,
    ) -> str:
        """Generate test code for a function."""
        raise NotImplementedError
```

#### CodegenContext

```python
from pydantic import BaseModel

class CodegenContext(BaseModel):
    """Context for code generation."""
    
    # Ticket information
    ticket_id: str
    ticket_title: str
    ticket_description: str
    
    # Repository information
    repo_url: str
    repo_branch: str
    
    # Code style preferences
    indent_size: int = 4
    use_tabs: bool = False
    max_line_length: int = 88
    
    # Language-specific settings
    language: str = "python"
    framework: str | None = None
    
    # Existing code context
    existing_imports: list[str] = []
    existing_functions: list[str] = []
```

#### Example: Django-Style Template

```python
class DjangoCodegenTemplate(CodegenTemplatePlugin):
    """Generate Django-style code."""
    
    name = "django-template"
    version = "1.0.0"
    languages = ["python"]
    
    async def generate_file_header(self, context: CodegenContext) -> str:
        return '''"""
{description}

Generated for ticket: {ticket_id}
"""

from django.db import models
from django.http import JsonResponse
from django.views import View
'''.format(
            description=context.ticket_title,
            ticket_id=context.ticket_id,
        )
    
    async def generate_class(
        self,
        context: CodegenContext,
        class_name: str,
        base_classes: list[str],
    ) -> str:
        bases = ", ".join(base_classes) if base_classes else "View"
        return f'''
class {class_name}({bases}):
    """
    {context.ticket_title}
    
    Implements functionality for {context.ticket_id}.
    """
    
    def get(self, request, *args, **kwargs):
        """Handle GET request."""
        return JsonResponse({{"status": "ok"}})
    
    def post(self, request, *args, **kwargs):
        """Handle POST request."""
        return JsonResponse({{"status": "created"}}, status=201)
'''
    
    async def generate_test(
        self,
        context: CodegenContext,
        target_function: str,
    ) -> str:
        return f'''
from django.test import TestCase, Client

class Test{target_function.title()}(TestCase):
    """Tests for {target_function}."""
    
    def setUp(self):
        self.client = Client()
    
    def test_{target_function}_get(self):
        """Test GET request."""
        response = self.client.get('/api/{target_function}/')
        self.assertEqual(response.status_code, 200)
    
    def test_{target_function}_post(self):
        """Test POST request."""
        response = self.client.post('/api/{target_function}/', {{}})
        self.assertEqual(response.status_code, 201)
'''
```

### 3. Notification Hook Plugins

Subscribe to JiraFlow events.

```python
from jiraflow.plugins.notifications import NotificationPlugin, Event

class CustomNotificationPlugin(NotificationPlugin):
    """Base class for notification plugins."""
    
    name: str = "custom-notification"
    version: str = "1.0.0"
    
    # Events to subscribe to
    subscribed_events: list[str] = ["*"]  # All events
    
    async def on_event(self, event: Event) -> None:
        """
        Handle an event.
        
        Args:
            event: The event that occurred
        """
        raise NotImplementedError
    
    async def filter_event(self, event: Event) -> bool:
        """
        Optional: Filter which events to process.
        Default: Process all subscribed events.
        """
        return event.type in self.subscribed_events or "*" in self.subscribed_events
```

#### Event Types

| Event Type | Description | Payload |
|------------|-------------|---------|
| `ticket.created` | New ticket created | `{ticket_id, title, description, ...}` |
| `ticket.updated` | Ticket updated | `{ticket_id, changes, ...}` |
| `ticket.triaged` | Ticket triage complete | `{ticket_id, score, priority, ...}` |
| `pr.created` | Pull request created | `{ticket_id, pr_url, files, ...}` |
| `pr.merged` | Pull request merged | `{ticket_id, pr_url, ...}` |
| `agent.started` | Agent task started | `{task_id, ticket_id, ...}` |
| `agent.completed` | Agent task completed | `{task_id, result, ...}` |
| `agent.failed` | Agent task failed | `{task_id, error, ...}` |
| `billing.subscription_changed` | Subscription updated | `{org_id, plan, ...}` |
| `billing.limit_reached` | Usage limit reached | `{org_id, limit_type, ...}` |

#### Example: Slack Notification Plugin

```python
import httpx
from jiraflow.plugins.notifications import NotificationPlugin, Event

class SlackNotificationPlugin(NotificationPlugin):
    """Send notifications to Slack."""
    
    name = "slack-notifications"
    version = "1.0.0"
    subscribed_events = [
        "ticket.triaged",
        "pr.created",
        "pr.merged",
        "agent.failed",
    ]
    
    def __init__(self, webhook_url: str, channel: str = "#jiraflow"):
        self.webhook_url = webhook_url
        self.channel = channel
    
    async def on_event(self, event: Event) -> None:
        message = self._format_message(event)
        
        async with httpx.AsyncClient() as client:
            await client.post(
                self.webhook_url,
                json={
                    "channel": self.channel,
                    "text": message,
                    "attachments": self._build_attachments(event),
                },
            )
    
    def _format_message(self, event: Event) -> str:
        if event.type == "ticket.triaged":
            return f"🎯 Ticket triaged: {event.payload['ticket_id']} (Priority: {event.payload['priority']})"
        elif event.type == "pr.created":
            return f"🔧 PR created for {event.payload['ticket_id']}: {event.payload['pr_url']}"
        elif event.type == "pr.merged":
            return f"✅ PR merged: {event.payload['ticket_id']}"
        elif event.type == "agent.failed":
            return f"❌ Agent failed on {event.payload['ticket_id']}: {event.payload['error']}"
        return f"Event: {event.type}"
    
    def _build_attachments(self, event: Event) -> list:
        return [{
            "color": self._get_color(event.type),
            "fields": [
                {"title": k, "value": str(v), "short": True}
                for k, v in event.payload.items()
            ][:10],  # Limit fields
        }]
    
    def _get_color(self, event_type: str) -> str:
        colors = {
            "ticket.triaged": "#36a64f",
            "pr.created": "#2196f3",
            "pr.merged": "#4caf50",
            "agent.failed": "#f44336",
        }
        return colors.get(event_type, "#808080")
```

### 4. Custom Action Plugins

Register new automation actions.

```python
from jiraflow.plugins.actions import ActionPlugin, ActionContext, ActionResult

class CustomActionPlugin(ActionPlugin):
    """Base class for custom actions."""
    
    name: str = "custom-action"
    version: str = "1.0.0"
    
    # Action identifier (used in workflows)
    action_id: str = "custom.action"
    
    # Human-readable description
    description: str = "A custom action"
    
    # Action parameters schema
    parameters_schema: dict = {}
    
    async def execute(
        self, 
        context: ActionContext,
        parameters: dict,
    ) -> ActionResult:
        """
        Execute the action.
        
        Args:
            context: Execution context
            parameters: Action parameters
            
        Returns:
            ActionResult with status and output
        """
        raise NotImplementedError
    
    async def validate_parameters(self, parameters: dict) -> list[str]:
        """
        Optional: Validate parameters before execution.
        Returns list of validation errors (empty if valid).
        """
        return []
```

#### Example: JIRA Comment Action

```python
class JiraCommentAction(ActionPlugin):
    """Add a comment to a JIRA ticket."""
    
    name = "jira-comment"
    version = "1.0.0"
    action_id = "jira.add_comment"
    description = "Add a comment to the associated JIRA ticket"
    
    parameters_schema = {
        "type": "object",
        "properties": {
            "comment": {
                "type": "string",
                "description": "Comment text to add",
            },
            "internal": {
                "type": "boolean",
                "description": "Make comment internal/private",
                "default": False,
            },
        },
        "required": ["comment"],
    }
    
    async def execute(
        self,
        context: ActionContext,
        parameters: dict,
    ) -> ActionResult:
        from jiraflow.integrations.jira import JiraClient
        
        try:
            client = JiraClient(
                base_url=context.integration_config["jira_url"],
                credentials=context.credentials,
            )
            
            await client.add_comment(
                issue_key=context.ticket.external_id,
                body=parameters["comment"],
                internal=parameters.get("internal", False),
            )
            
            return ActionResult(
                success=True,
                message="Comment added successfully",
            )
        except Exception as e:
            return ActionResult(
                success=False,
                error=str(e),
            )
```

## Plugin Registration

### Programmatic Registration

```python
from jiraflow.plugins import register_plugin, unregister_plugin

# Register a plugin
plugin = SecurityTriagePlugin()
register_plugin(plugin)

# Unregister a plugin
unregister_plugin("security-priority")
```

### Configuration-Based Registration

Add to `jiraflow.yaml`:

```yaml
plugins:
  triage_rules:
    - module: mycompany.plugins.security
      class: SecurityTriagePlugin
      config:
        severity_threshold: 7
    
    - module: mycompany.plugins.sla
      class: SLATriagePlugin
  
  codegen_templates:
    - module: mycompany.plugins.django
      class: DjangoCodegenTemplate
  
  notifications:
    - module: mycompany.plugins.slack
      class: SlackNotificationPlugin
      config:
        webhook_url: ${SLACK_WEBHOOK_URL}
        channel: "#jiraflow-alerts"
  
  actions:
    - module: mycompany.plugins.jira
      class: JiraCommentAction
```

### Plugin Discovery

JiraFlow automatically discovers plugins from:

1. `plugins/` directory in the project root
2. Installed Python packages with `jiraflow.plugins` entry point
3. Configured plugin modules in `jiraflow.yaml`

## Plugin Lifecycle

```
┌─────────────────────────────────────────────────────────────────┐
│                        Plugin Lifecycle                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐ │
│   │  Init    │───►│ Register │───►│  Active  │───►│ Shutdown │ │
│   └──────────┘    └──────────┘    └──────────┘    └──────────┘ │
│        │               │               │               │        │
│        ▼               ▼               ▼               ▼        │
│   __init__()      on_register()   (processing)   on_shutdown() │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### Lifecycle Hooks

```python
class MyPlugin(TriageRulePlugin):
    
    async def on_register(self) -> None:
        """Called when plugin is registered."""
        self.logger.info(f"Plugin {self.name} registered")
        await self._load_resources()
    
    async def on_shutdown(self) -> None:
        """Called when plugin is being unregistered."""
        await self._cleanup_resources()
```

## Error Handling

Plugins should handle errors gracefully:

```python
from jiraflow.plugins.exceptions import PluginError, PluginConfigError

class RobustPlugin(TriageRulePlugin):
    
    async def score(self, ticket: Ticket) -> TriageScore:
        try:
            # Plugin logic
            result = await self._calculate_score(ticket)
            return result
        except ExternalAPIError as e:
            # Log but don't fail the entire triage
            self.logger.warning(f"External API error: {e}")
            return TriageScore()  # Return neutral score
        except Exception as e:
            # Unexpected error - log and re-raise
            self.logger.error(f"Plugin error: {e}", exc_info=True)
            raise PluginError(f"Failed to score ticket: {e}") from e
```

## Testing Plugins

```python
import pytest
from jiraflow.plugins.testing import PluginTestCase

class TestSecurityTriagePlugin(PluginTestCase):
    """Tests for SecurityTriagePlugin."""
    
    @pytest.fixture
    def plugin(self):
        return SecurityTriagePlugin()
    
    @pytest.mark.asyncio
    async def test_security_keyword_boost(self, plugin):
        """Security keywords should boost priority."""
        ticket = self.create_ticket(
            title="SQL injection vulnerability in login",
            description="Found SQL injection in auth module",
        )
        
        score = await plugin.score(ticket)
        
        assert score.priority_boost > 0
        assert "security" in score.tags
    
    @pytest.mark.asyncio
    async def test_no_security_keywords(self, plugin):
        """Non-security tickets should not be boosted."""
        ticket = self.create_ticket(
            title="Add dark mode to dashboard",
            description="Users want a dark theme option",
        )
        
        score = await plugin.score(ticket)
        
        assert score.priority_boost == 0
        assert "security" not in score.tags
```

## API Reference

### Core Interfaces

| Interface | Description |
|-----------|-------------|
| `Plugin` | Base class for all plugins |
| `TriageRulePlugin` | Custom triage scoring |
| `CodegenTemplatePlugin` | Code generation templates |
| `NotificationPlugin` | Event notifications |
| `ActionPlugin` | Custom automation actions |

### Plugin Registry

| Function | Description |
|----------|-------------|
| `register_plugin(plugin)` | Register a plugin instance |
| `unregister_plugin(name)` | Unregister a plugin by name |
| `get_plugin(name)` | Get a registered plugin |
| `list_plugins(type)` | List plugins of a specific type |

### Events

| Method | Description |
|--------|-------------|
| `emit_event(type, payload)` | Emit an event to all subscribers |
| `subscribe(type, handler)` | Subscribe to an event type |
| `unsubscribe(type, handler)` | Unsubscribe from an event type |

## Best Practices

1. **Idempotency**: Plugin actions should be idempotent when possible
2. **Timeouts**: Set reasonable timeouts for external API calls
3. **Logging**: Use structured logging with plugin context
4. **Configuration**: Accept configuration via constructor, not globals
5. **Testing**: Write unit tests for all plugin logic
6. **Versioning**: Follow semantic versioning for plugins
7. **Documentation**: Document all parameters and behaviors

## Examples Repository

See the [jiraflow-plugins](https://github.com/example/jiraflow-plugins) repository for:

- Example plugin implementations
- Plugin templates
- Integration guides
- Community plugins

## Support

- **Documentation**: https://docs.jiraflow.dev/plugins
- **GitHub Issues**: https://github.com/example/jiraflow/issues
- **Discord**: https://discord.gg/jiraflow
