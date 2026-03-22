# SPDX-License-Identifier: MIT
"""Tests for rule builder and evaluation."""


from jiraflow.nocode.rules import (
    ActionType,
    ConditionGroup,
    ConditionOperator,
    LogicalOperator,
    RuleAction,
    RuleBuilder,
    RuleCondition,
    get_operators_for_field_type,
)


class TestRuleCondition:
    """Tests for RuleCondition evaluation."""

    def test_equals_operator(self):
        """Test equals operator."""
        condition = RuleCondition(
            id="c1",
            field="status",
            operator=ConditionOperator.EQUALS,
            value="open",
        )

        assert condition.evaluate({"status": "open"}) is True
        assert condition.evaluate({"status": "closed"}) is False

    def test_not_equals_operator(self):
        """Test not equals operator."""
        condition = RuleCondition(
            id="c1",
            field="status",
            operator=ConditionOperator.NOT_EQUALS,
            value="closed",
        )

        assert condition.evaluate({"status": "open"}) is True
        assert condition.evaluate({"status": "closed"}) is False

    def test_greater_than_operator(self):
        """Test greater than operator."""
        condition = RuleCondition(
            id="c1",
            field="priority",
            operator=ConditionOperator.GREATER_THAN,
            value=5,
        )

        assert condition.evaluate({"priority": 10}) is True
        assert condition.evaluate({"priority": 5}) is False
        assert condition.evaluate({"priority": 3}) is False

    def test_contains_operator(self):
        """Test contains operator for strings."""
        condition = RuleCondition(
            id="c1",
            field="description",
            operator=ConditionOperator.CONTAINS,
            value="bug",
        )

        assert condition.evaluate({"description": "This is a bug report"}) is True
        assert condition.evaluate({"description": "Feature request"}) is False

    def test_in_operator(self):
        """Test in operator."""
        condition = RuleCondition(
            id="c1",
            field="type",
            operator=ConditionOperator.IN,
            value=["bug", "defect", "issue"],
        )

        assert condition.evaluate({"type": "bug"}) is True
        assert condition.evaluate({"type": "feature"}) is False

    def test_is_empty_operator(self):
        """Test is_empty operator."""
        condition = RuleCondition(
            id="c1",
            field="assignee",
            operator=ConditionOperator.IS_EMPTY,
        )

        assert condition.evaluate({"assignee": None}) is True
        assert condition.evaluate({"assignee": ""}) is True
        assert condition.evaluate({"assignee": []}) is True
        assert condition.evaluate({"assignee": "john"}) is False

    def test_nested_field_access(self):
        """Test accessing nested fields."""
        condition = RuleCondition(
            id="c1",
            field="ticket.status.name",
            operator=ConditionOperator.EQUALS,
            value="Open",
        )

        data = {"ticket": {"status": {"name": "Open"}}}
        assert condition.evaluate(data) is True

        data = {"ticket": {"status": {"name": "Closed"}}}
        assert condition.evaluate(data) is False

    def test_between_operator(self):
        """Test between operator."""
        condition = RuleCondition(
            id="c1",
            field="score",
            operator=ConditionOperator.BETWEEN,
            value=10,
            secondary_value=20,
        )

        assert condition.evaluate({"score": 15}) is True
        assert condition.evaluate({"score": 10}) is True
        assert condition.evaluate({"score": 20}) is True
        assert condition.evaluate({"score": 5}) is False
        assert condition.evaluate({"score": 25}) is False


class TestConditionGroup:
    """Tests for ConditionGroup evaluation."""

    def test_and_group(self):
        """Test AND logical operator."""
        group = ConditionGroup(
            id="g1",
            logical_operator=LogicalOperator.AND,
            conditions=[
                RuleCondition(
                    id="c1",
                    field="type",
                    operator=ConditionOperator.EQUALS,
                    value="bug",
                ),
                RuleCondition(
                    id="c2",
                    field="priority",
                    operator=ConditionOperator.EQUALS,
                    value="high",
                ),
            ],
        )

        assert group.evaluate({"type": "bug", "priority": "high"}) is True
        assert group.evaluate({"type": "bug", "priority": "low"}) is False
        assert group.evaluate({"type": "feature", "priority": "high"}) is False

    def test_or_group(self):
        """Test OR logical operator."""
        group = ConditionGroup(
            id="g1",
            logical_operator=LogicalOperator.OR,
            conditions=[
                RuleCondition(
                    id="c1",
                    field="type",
                    operator=ConditionOperator.EQUALS,
                    value="bug",
                ),
                RuleCondition(
                    id="c2",
                    field="type",
                    operator=ConditionOperator.EQUALS,
                    value="defect",
                ),
            ],
        )

        assert group.evaluate({"type": "bug"}) is True
        assert group.evaluate({"type": "defect"}) is True
        assert group.evaluate({"type": "feature"}) is False

    def test_empty_group(self):
        """Test empty condition group returns True."""
        group = ConditionGroup(
            id="g1",
            logical_operator=LogicalOperator.AND,
            conditions=[],
        )

        assert group.evaluate({}) is True


class TestRuleBuilder:
    """Tests for RuleBuilder."""

    def test_build_simple_rule(self):
        """Test building a simple rule."""
        rule = (
            RuleBuilder()
            .name("Auto-assign bugs")
            .description("Assign bugs to dev team")
            .trigger("ticket_created")
            .when("type", ConditionOperator.EQUALS, "bug")
            .then(ActionType.ASSIGN_USER, {"user": "dev-team"})
            .build()
        )

        assert rule.name == "Auto-assign bugs"
        assert rule.trigger_type == "ticket_created"
        assert len(rule.actions) == 1

    def test_build_rule_with_and_conditions(self):
        """Test building rule with AND conditions."""
        rule = (
            RuleBuilder()
            .name("Critical bug handler")
            .trigger("ticket_created")
            .when("type", ConditionOperator.EQUALS, "bug")
            .and_when("priority", ConditionOperator.EQUALS, "critical")
            .then(ActionType.SEND_NOTIFICATION, {"channel": "#alerts"})
            .build()
        )

        data = {"type": "bug", "priority": "critical"}
        assert rule.evaluate(data) is True

        data = {"type": "bug", "priority": "low"}
        assert rule.evaluate(data) is False

    def test_build_rule_with_multiple_actions(self):
        """Test building rule with multiple actions."""
        rule = (
            RuleBuilder()
            .name("Bug workflow")
            .trigger("ticket_created")
            .when("type", ConditionOperator.EQUALS, "bug")
            .assign("dev-team")
            .add_label("needs-triage")
            .notify("#bugs", "New bug: {{ticket.key}}")
            .build()
        )

        assert len(rule.actions) == 3

    def test_convenience_methods(self):
        """Test convenience methods for common actions."""
        rule = (
            RuleBuilder()
            .name("Test")
            .trigger("ticket_updated")
            .when("status", ConditionOperator.EQUALS, "done")
            .set_field("resolved", True)
            .change_status("closed")
            .comment("Automatically closed")
            .build()
        )

        action_types = [a.type for a in rule.actions]
        assert ActionType.SET_FIELD in action_types
        assert ActionType.CHANGE_STATUS in action_types
        assert ActionType.ADD_COMMENT in action_types


class TestRuleEvaluation:
    """Tests for complete rule evaluation."""

    def test_evaluate_returns_matching_actions(self):
        """Test that evaluation returns correct actions."""
        rule = (
            RuleBuilder()
            .name("Test")
            .trigger("ticket_created")
            .when("type", ConditionOperator.EQUALS, "bug")
            .then(ActionType.ADD_LABEL, {"label": "bug"})
            .then(ActionType.ASSIGN_USER, {"user": "team"})
            .build()
        )

        data = {"type": "bug"}
        assert rule.evaluate(data) is True
        actions = rule.get_actions_to_run(data)
        assert len(actions) == 2

    def test_conditional_action(self):
        """Test action with its own condition."""
        # Action that only runs for high priority
        conditional_action = RuleAction(
            id="a1",
            type=ActionType.SEND_NOTIFICATION,
            config={"channel": "#urgent"},
            condition=RuleCondition(
                id="ac1",
                field="priority",
                operator=ConditionOperator.EQUALS,
                value="high",
            ),
        )

        rule = (
            RuleBuilder()
            .name("Test")
            .trigger("ticket_created")
            .when("type", ConditionOperator.EQUALS, "bug")
            .build()
        )
        rule.actions.append(conditional_action)

        # High priority - action should run
        data = {"type": "bug", "priority": "high"}
        actions = rule.get_actions_to_run(data)
        assert len(actions) == 1

        # Low priority - action should not run
        data = {"type": "bug", "priority": "low"}
        actions = rule.get_actions_to_run(data)
        assert len(actions) == 0


class TestFieldTypeOperators:
    """Tests for field type operator mapping."""

    def test_string_operators(self):
        """Test operators available for string fields."""
        ops = get_operators_for_field_type("string")
        assert ConditionOperator.EQUALS in ops
        assert ConditionOperator.CONTAINS in ops
        assert ConditionOperator.STARTS_WITH in ops

    def test_number_operators(self):
        """Test operators available for number fields."""
        ops = get_operators_for_field_type("number")
        assert ConditionOperator.GREATER_THAN in ops
        assert ConditionOperator.BETWEEN in ops

    def test_boolean_operators(self):
        """Test operators available for boolean fields."""
        ops = get_operators_for_field_type("boolean")
        assert ConditionOperator.IS_TRUE in ops
        assert ConditionOperator.IS_FALSE in ops
