"""
Workflow automation engine for executing rules.
"""

import asyncio
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import structlog

from jiraflow.automation.rules import ActionType, Rule, RuleAction
from jiraflow.automation.triggers import TriggerEvent, TriggerHistory

logger = structlog.get_logger()


class WorkflowEngine:
    """
    Executes automation rules and workflows.

    Features:
    - Event-driven rule evaluation
    - Prioritized rule execution
    - Action chaining
    - Error handling and retries
    - Execution history
    """

    def __init__(self):
        self._rules: dict[str, list[Rule]] = {}  # org_id -> rules
        self._action_handlers: dict[ActionType, callable] = {}
        self._setup_default_handlers()

    def _setup_default_handlers(self) -> None:
        """Register default action handlers."""
        # These would be implemented with actual integrations
        self._action_handlers = {
            ActionType.UPDATE_FIELD: self._handle_update_field,
            ActionType.ADD_LABEL: self._handle_add_label,
            ActionType.REMOVE_LABEL: self._handle_remove_label,
            ActionType.TRANSITION: self._handle_transition,
            ActionType.ADD_COMMENT: self._handle_add_comment,
            ActionType.ASSIGN: self._handle_assign,
            ActionType.SET_PRIORITY: self._handle_set_priority,
            ActionType.RUN_TRIAGE: self._handle_run_triage,
            ActionType.DISPATCH_AGENT: self._handle_dispatch_agent,
            ActionType.SEND_NOTIFICATION: self._handle_send_notification,
            ActionType.SEND_SLACK: self._handle_send_slack,
            ActionType.CALL_WEBHOOK: self._handle_call_webhook,
        }

    async def process_event(
        self,
        event: TriggerEvent,
    ) -> list[TriggerHistory]:
        """
        Process a trigger event through all matching rules.

        Args:
            event: The trigger event to process

        Returns:
            List of execution histories
        """
        str(event.organization_id)
        histories = []

        # Get rules for this organization
        rules = await self._get_rules_for_org(event.organization_id)

        # Sort by priority (higher first)
        rules.sort(key=lambda r: r.priority, reverse=True)

        # Build evaluation context
        context = {
            "event": event.model_dump(),
            **event.context,
        }

        # Evaluate and execute matching rules
        for rule in rules:
            if rule.evaluate(context):
                history = await self._execute_rule(rule, event, context)
                histories.append(history)

        logger.info(
            "event_processed",
            event_type=event.trigger_type.value,
            rules_matched=len(histories),
        )

        return histories

    async def _get_rules_for_org(self, organization_id: UUID) -> list[Rule]:
        """Get all enabled rules for an organization."""
        # Would fetch from database
        org_key = str(organization_id)
        return self._rules.get(org_key, [])

    async def _execute_rule(
        self,
        rule: Rule,
        event: TriggerEvent,
        context: dict[str, Any],
    ) -> TriggerHistory:
        """Execute a single rule's actions."""
        history = TriggerHistory(
            id=f"hist_{datetime.now(UTC).timestamp()}",
            rule_id=rule.id,
            trigger_event_id=event.id,
            organization_id=event.organization_id,
            triggered_at=datetime.now(UTC),
            status="running",
        )

        try:
            for action in rule.actions:
                # Handle delay
                if action.delay_seconds > 0:
                    await asyncio.sleep(action.delay_seconds)

                # Execute action
                result = await self._execute_action(action, context)

                history.actions_executed.append(
                    {
                        "type": action.type.value,
                        "config": action.config,
                        "result": result,
                        "timestamp": datetime.now(UTC).isoformat(),
                    }
                )

            history.status = "completed"
            history.completed_at = datetime.now(UTC)

            # Update rule stats
            rule.last_triggered_at = datetime.now(UTC)
            rule.trigger_count += 1

        except Exception as e:
            history.status = "failed"
            history.error = str(e)
            history.completed_at = datetime.now(UTC)

            logger.error(
                "rule_execution_failed",
                rule_id=rule.id,
                error=str(e),
            )

        return history

    async def _execute_action(
        self,
        action: RuleAction,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Execute a single action."""
        handler = self._action_handlers.get(action.type)

        if not handler:
            logger.warning("unknown_action_type", action_type=action.type.value)
            return {"status": "skipped", "reason": "unknown_action_type"}

        try:
            result = await handler(action.config, context)
            return {"status": "success", "result": result}
        except Exception as e:
            if action.continue_on_error:
                return {"status": "error", "error": str(e)}
            raise

    # Action handlers
    async def _handle_update_field(
        self,
        config: dict[str, Any],
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Handle field update action."""
        field = config.get("field")
        value = config.get("value")

        # Would update via Jira API
        logger.info("action_update_field", field=field, value=value)
        return {"field": field, "value": value}

    async def _handle_add_label(
        self,
        config: dict[str, Any],
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Handle add label action."""
        label = config.get("label")

        logger.info("action_add_label", label=label)
        return {"label": label}

    async def _handle_remove_label(
        self,
        config: dict[str, Any],
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Handle remove label action."""
        label = config.get("label")

        logger.info("action_remove_label", label=label)
        return {"label": label}

    async def _handle_transition(
        self,
        config: dict[str, Any],
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Handle status transition action."""
        to_status = config.get("to_status")

        logger.info("action_transition", to_status=to_status)
        return {"to_status": to_status}

    async def _handle_add_comment(
        self,
        config: dict[str, Any],
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Handle add comment action."""
        comment = config.get("comment", "")

        # Template variable substitution
        for key, value in context.items():
            if isinstance(value, (str, int, float)):
                comment = comment.replace(f"{{{{ {key} }}}}", str(value))

        logger.info("action_add_comment")
        return {"comment_added": True}

    async def _handle_assign(
        self,
        config: dict[str, Any],
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Handle assignment action."""
        assignee = config.get("assignee")

        logger.info("action_assign", assignee=assignee)
        return {"assignee": assignee}

    async def _handle_set_priority(
        self,
        config: dict[str, Any],
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Handle set priority action."""
        priority = config.get("priority")

        logger.info("action_set_priority", priority=priority)
        return {"priority": priority}

    async def _handle_run_triage(
        self,
        config: dict[str, Any],
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Handle run triage action."""
        ticket_id = context.get("event", {}).get("data", {}).get("ticket_id")

        # Would queue triage job
        logger.info("action_run_triage", ticket_id=ticket_id)
        return {"triage_queued": True, "ticket_id": ticket_id}

    async def _handle_dispatch_agent(
        self,
        config: dict[str, Any],
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Handle dispatch agent action."""
        ticket_id = context.get("event", {}).get("data", {}).get("ticket_id")
        agent_type = config.get("agent_type", "fix")

        # Would dispatch to agent orchestrator
        logger.info("action_dispatch_agent", ticket_id=ticket_id, agent_type=agent_type)
        return {"agent_dispatched": True, "agent_type": agent_type}

    async def _handle_send_notification(
        self,
        config: dict[str, Any],
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Handle send notification action."""
        recipients = config.get("recipients", [])
        config.get("message", "")

        logger.info("action_send_notification", recipients=recipients)
        return {"notified": recipients}

    async def _handle_send_slack(
        self,
        config: dict[str, Any],
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Handle send Slack message action."""
        channel = config.get("channel")
        config.get("message", "")

        # Would send via Slack API
        logger.info("action_send_slack", channel=channel)
        return {"channel": channel, "sent": True}

    async def _handle_call_webhook(
        self,
        config: dict[str, Any],
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Handle webhook call action."""
        url = config.get("url")
        method = config.get("method", "POST")

        # Would make HTTP request
        logger.info("action_call_webhook", url=url, method=method)
        return {"url": url, "called": True}

    # Rule management
    async def register_rule(self, rule: Rule) -> None:
        """Register a rule for an organization."""
        org_key = str(rule.organization_id)

        if org_key not in self._rules:
            self._rules[org_key] = []

        self._rules[org_key].append(rule)

        logger.info(
            "rule_registered",
            rule_id=rule.id,
            organization_id=org_key,
        )

    async def unregister_rule(self, rule_id: str, organization_id: UUID) -> bool:
        """Remove a rule."""
        org_key = str(organization_id)

        if org_key in self._rules:
            self._rules[org_key] = [r for r in self._rules[org_key] if r.id != rule_id]
            return True

        return False


# Global workflow engine
workflow_engine = WorkflowEngine()
