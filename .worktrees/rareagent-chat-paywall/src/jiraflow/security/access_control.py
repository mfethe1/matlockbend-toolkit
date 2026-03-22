"""
Fine-grained access control and policy enforcement.
"""

import re
from collections.abc import Callable
from datetime import datetime
from enum import Enum
from typing import Any
from uuid import uuid4

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class Permission(str, Enum):
    """Standard permissions."""

    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    LIST = "list"
    EXECUTE = "execute"
    ADMIN = "admin"


class Effect(str, Enum):
    """Policy effect."""

    ALLOW = "allow"
    DENY = "deny"


class Principal(BaseModel):
    """A security principal (user, role, group, service)."""

    id: str
    type: str  # user, role, group, service
    name: str
    attributes: dict[str, Any] = Field(default_factory=dict)


class Resource(BaseModel):
    """A protected resource."""

    type: str  # ticket, organization, integration, etc.
    id: str | None = None
    attributes: dict[str, Any] = Field(default_factory=dict)

    def matches(self, pattern: str) -> bool:
        """Check if resource matches a pattern."""
        if pattern == "*":
            return True

        # Format: type:id or type:*
        parts = pattern.split(":")
        if len(parts) != 2:
            return False

        type_pattern, id_pattern = parts

        if type_pattern != "*" and type_pattern != self.type:
            return False

        if id_pattern != "*" and id_pattern != self.id:
            return False

        return True


class Condition(BaseModel):
    """A policy condition."""

    type: str  # string_equals, ip_address, date_greater_than, etc.
    key: str  # Attribute to check
    values: list[Any] = Field(default_factory=list)


class PolicyStatement(BaseModel):
    """A single statement in a policy."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    effect: Effect
    actions: list[str]  # Permission patterns
    resources: list[str]  # Resource patterns
    conditions: list[Condition] = Field(default_factory=list)
    principals: list[str] = Field(default_factory=list)  # Principal patterns


class Policy(BaseModel):
    """An access control policy."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    description: str = ""
    version: str = "1.0"
    statements: list[PolicyStatement] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class Role(BaseModel):
    """A role that can be assigned to principals."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    description: str = ""
    policies: list[str] = Field(default_factory=list)  # Policy IDs
    permissions: list[str] = Field(default_factory=list)  # Direct permissions
    inherits: list[str] = Field(default_factory=list)  # Parent role IDs
    created_at: datetime = Field(default_factory=datetime.utcnow)


class AccessDecision(BaseModel):
    """Result of an access decision."""

    allowed: bool
    effect: Effect
    matched_statement: str | None = None
    matched_policy: str | None = None
    reason: str = ""
    evaluated_at: datetime = Field(default_factory=datetime.utcnow)


class AccessContext(BaseModel):
    """Context for access evaluation."""

    principal: Principal
    action: str
    resource: Resource
    environment: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class AttributeBasedAccessControl:
    """
    Attribute-Based Access Control (ABAC) engine.

    Features:
    - Policy-based access control
    - Attribute conditions
    - Resource patterns
    - Principal patterns
    - Deny-override evaluation
    """

    def __init__(self):
        self._policies: dict[str, Policy] = {}
        self._roles: dict[str, Role] = {}
        self._principal_roles: dict[str, list[str]] = {}  # principal_id -> role_ids
        self._condition_evaluators: dict[str, Callable] = {}

        # Register default condition evaluators
        self._register_default_evaluators()

    def _register_default_evaluators(self) -> None:
        """Register default condition evaluators."""
        self._condition_evaluators["string_equals"] = self._eval_string_equals
        self._condition_evaluators["string_not_equals"] = self._eval_string_not_equals
        self._condition_evaluators["string_like"] = self._eval_string_like
        self._condition_evaluators["ip_address"] = self._eval_ip_address
        self._condition_evaluators["date_greater_than"] = self._eval_date_greater_than
        self._condition_evaluators["date_less_than"] = self._eval_date_less_than
        self._condition_evaluators["bool"] = self._eval_bool
        self._condition_evaluators["numeric_equals"] = self._eval_numeric_equals
        self._condition_evaluators["numeric_greater_than"] = self._eval_numeric_greater_than
        self._condition_evaluators["numeric_less_than"] = self._eval_numeric_less_than

    def register_policy(self, policy: Policy) -> None:
        """Register an access control policy."""
        self._policies[policy.id] = policy
        logger.info("policy_registered", policy_id=policy.id, name=policy.name)

    def register_role(self, role: Role) -> None:
        """Register a role."""
        self._roles[role.id] = role
        logger.info("role_registered", role_id=role.id, name=role.name)

    def assign_role(self, principal_id: str, role_id: str) -> None:
        """Assign a role to a principal."""
        if principal_id not in self._principal_roles:
            self._principal_roles[principal_id] = []

        if role_id not in self._principal_roles[principal_id]:
            self._principal_roles[principal_id].append(role_id)

        logger.info("role_assigned", principal_id=principal_id, role_id=role_id)

    def revoke_role(self, principal_id: str, role_id: str) -> None:
        """Revoke a role from a principal."""
        if principal_id in self._principal_roles:
            self._principal_roles[principal_id] = [
                r for r in self._principal_roles[principal_id] if r != role_id
            ]

        logger.info("role_revoked", principal_id=principal_id, role_id=role_id)

    def get_principal_roles(self, principal_id: str) -> list[Role]:
        """Get all roles for a principal (including inherited)."""
        role_ids = set(self._principal_roles.get(principal_id, []))
        visited = set()
        all_roles = []

        def collect_roles(rid: str):
            if rid in visited:
                return
            visited.add(rid)

            role = self._roles.get(rid)
            if role:
                all_roles.append(role)
                for parent_id in role.inherits:
                    collect_roles(parent_id)

        for rid in role_ids:
            collect_roles(rid)

        return all_roles

    def get_principal_policies(self, principal_id: str) -> list[Policy]:
        """Get all policies applicable to a principal."""
        roles = self.get_principal_roles(principal_id)
        policy_ids = set()

        for role in roles:
            policy_ids.update(role.policies)

        return [self._policies[pid] for pid in policy_ids if pid in self._policies]

    def evaluate(self, context: AccessContext) -> AccessDecision:
        """Evaluate access request."""
        # Get applicable policies
        policies = self.get_principal_policies(context.principal.id)

        # Default deny
        decision = AccessDecision(
            allowed=False,
            effect=Effect.DENY,
            reason="No matching policy",
        )

        allow_found = False
        deny_found = False

        for policy in policies:
            for statement in policy.statements:
                if self._matches_statement(context, statement):
                    if statement.effect == Effect.DENY:
                        deny_found = True
                        decision = AccessDecision(
                            allowed=False,
                            effect=Effect.DENY,
                            matched_statement=statement.id,
                            matched_policy=policy.id,
                            reason="Explicit deny",
                        )
                        # Deny overrides allow - return immediately
                        logger.info(
                            "access_denied",
                            principal=context.principal.id,
                            action=context.action,
                            resource=f"{context.resource.type}:{context.resource.id}",
                            policy=policy.id,
                        )
                        return decision

                    elif statement.effect == Effect.ALLOW:
                        allow_found = True
                        decision = AccessDecision(
                            allowed=True,
                            effect=Effect.ALLOW,
                            matched_statement=statement.id,
                            matched_policy=policy.id,
                            reason="Explicit allow",
                        )

        if allow_found and not deny_found:
            logger.info(
                "access_allowed",
                principal=context.principal.id,
                action=context.action,
                resource=f"{context.resource.type}:{context.resource.id}",
                policy=decision.matched_policy,
            )
        else:
            logger.info(
                "access_denied_default",
                principal=context.principal.id,
                action=context.action,
                resource=f"{context.resource.type}:{context.resource.id}",
            )

        return decision

    def _matches_statement(
        self,
        context: AccessContext,
        statement: PolicyStatement,
    ) -> bool:
        """Check if context matches a policy statement."""
        # Check principal match
        if statement.principals:
            principal_match = any(
                self._matches_principal(context.principal, pattern)
                for pattern in statement.principals
            )
            if not principal_match:
                return False

        # Check action match
        action_match = any(
            self._matches_pattern(context.action, pattern) for pattern in statement.actions
        )
        if not action_match:
            return False

        # Check resource match
        resource_match = any(context.resource.matches(pattern) for pattern in statement.resources)
        if not resource_match:
            return False

        # Check conditions
        for condition in statement.conditions:
            if not self._evaluate_condition(context, condition):
                return False

        return True

    def _matches_principal(self, principal: Principal, pattern: str) -> bool:
        """Check if principal matches pattern."""
        if pattern == "*":
            return True

        # Format: type:id or type:*
        parts = pattern.split(":")
        if len(parts) != 2:
            return False

        type_pattern, id_pattern = parts

        if type_pattern != "*" and type_pattern != principal.type:
            return False

        if id_pattern != "*" and id_pattern != principal.id:
            return False

        return True

    def _matches_pattern(self, value: str, pattern: str) -> bool:
        """Check if value matches glob pattern."""
        if pattern == "*":
            return True

        # Convert glob to regex
        regex = pattern.replace("*", ".*").replace("?", ".")
        return bool(re.fullmatch(regex, value))

    def _evaluate_condition(
        self,
        context: AccessContext,
        condition: Condition,
    ) -> bool:
        """Evaluate a condition."""
        evaluator = self._condition_evaluators.get(condition.type)
        if not evaluator:
            logger.warning("unknown_condition_type", type=condition.type)
            return False

        # Get value from context
        value = self._get_context_value(context, condition.key)

        return evaluator(value, condition.values)

    def _get_context_value(self, context: AccessContext, key: str) -> Any:
        """Get a value from the context."""
        parts = key.split(".")

        if parts[0] == "principal":
            if len(parts) > 1:
                if parts[1] == "id":
                    return context.principal.id
                elif parts[1] == "type":
                    return context.principal.type
                elif len(parts) > 2 and parts[1] == "attributes":
                    return context.principal.attributes.get(parts[2])
        elif parts[0] == "resource":
            if len(parts) > 1:
                if parts[1] == "type":
                    return context.resource.type
                elif parts[1] == "id":
                    return context.resource.id
                elif len(parts) > 2 and parts[1] == "attributes":
                    return context.resource.attributes.get(parts[2])
        elif parts[0] == "environment":
            if len(parts) > 1:
                return context.environment.get(parts[1])

        return None

    # Condition evaluators
    def _eval_string_equals(self, value: Any, expected: list[Any]) -> bool:
        return str(value) in [str(e) for e in expected]

    def _eval_string_not_equals(self, value: Any, expected: list[Any]) -> bool:
        return str(value) not in [str(e) for e in expected]

    def _eval_string_like(self, value: Any, patterns: list[Any]) -> bool:
        for pattern in patterns:
            regex = str(pattern).replace("*", ".*").replace("?", ".")
            if re.fullmatch(regex, str(value)):
                return True
        return False

    def _eval_ip_address(self, value: Any, allowed: list[Any]) -> bool:
        # Simple IP matching - could be extended for CIDR
        return str(value) in [str(a) for a in allowed]

    def _eval_date_greater_than(self, value: Any, threshold: list[Any]) -> bool:
        if not threshold:
            return False
        if isinstance(value, datetime):
            return value > datetime.fromisoformat(str(threshold[0]))
        return False

    def _eval_date_less_than(self, value: Any, threshold: list[Any]) -> bool:
        if not threshold:
            return False
        if isinstance(value, datetime):
            return value < datetime.fromisoformat(str(threshold[0]))
        return False

    def _eval_bool(self, value: Any, expected: list[Any]) -> bool:
        return bool(value) in [bool(e) for e in expected]

    def _eval_numeric_equals(self, value: Any, expected: list[Any]) -> bool:
        try:
            return float(value) in [float(e) for e in expected]
        except (TypeError, ValueError):
            return False

    def _eval_numeric_greater_than(self, value: Any, threshold: list[Any]) -> bool:
        if not threshold:
            return False
        try:
            return float(value) > float(threshold[0])
        except (TypeError, ValueError):
            return False

    def _eval_numeric_less_than(self, value: Any, threshold: list[Any]) -> bool:
        if not threshold:
            return False
        try:
            return float(value) < float(threshold[0])
        except (TypeError, ValueError):
            return False


class ResourcePolicy(BaseModel):
    """Resource-based policy (attached to a resource)."""

    resource_type: str
    resource_id: str
    statements: list[PolicyStatement] = Field(default_factory=list)


class PermissionBoundary(BaseModel):
    """Permission boundary for a principal."""

    principal_id: str
    max_permissions: list[str] = Field(default_factory=list)
    denied_actions: list[str] = Field(default_factory=list)
    denied_resources: list[str] = Field(default_factory=list)


class AccessControlList(BaseModel):
    """Access control list for a resource."""

    resource_type: str
    resource_id: str
    owner: str
    entries: list[dict[str, Any]] = Field(default_factory=list)  # principal -> permissions


class PolicyEngine:
    """
    Comprehensive policy engine combining multiple access control models.

    Features:
    - ABAC (Attribute-Based Access Control)
    - RBAC (Role-Based Access Control)
    - Resource-based policies
    - Permission boundaries
    - ACLs
    """

    def __init__(self):
        self.abac = AttributeBasedAccessControl()
        self._resource_policies: dict[str, ResourcePolicy] = {}
        self._permission_boundaries: dict[str, PermissionBoundary] = {}
        self._acls: dict[str, AccessControlList] = {}

    def set_resource_policy(self, policy: ResourcePolicy) -> None:
        """Set a resource-based policy."""
        key = f"{policy.resource_type}:{policy.resource_id}"
        self._resource_policies[key] = policy

    def set_permission_boundary(self, boundary: PermissionBoundary) -> None:
        """Set a permission boundary for a principal."""
        self._permission_boundaries[boundary.principal_id] = boundary

    def set_acl(self, acl: AccessControlList) -> None:
        """Set an ACL for a resource."""
        key = f"{acl.resource_type}:{acl.resource_id}"
        self._acls[key] = acl

    def check_access(
        self,
        principal: Principal,
        action: str,
        resource: Resource,
        environment: dict[str, Any] | None = None,
    ) -> AccessDecision:
        """
        Check access using all applicable policies.

        Evaluation order:
        1. Permission boundary (if set) - must allow
        2. Resource-based policy - can allow or deny
        3. Identity-based policy (ABAC) - can allow
        4. ACL (if exists) - can allow

        Explicit deny from any source overrides allows.
        """
        context = AccessContext(
            principal=principal,
            action=action,
            resource=resource,
            environment=environment or {},
        )

        # 1. Check permission boundary
        boundary = self._permission_boundaries.get(principal.id)
        if boundary:
            if action in boundary.denied_actions:
                return AccessDecision(
                    allowed=False,
                    effect=Effect.DENY,
                    reason="Permission boundary denies action",
                )

            resource_key = f"{resource.type}:{resource.id}"
            for pattern in boundary.denied_resources:
                if resource.matches(pattern):
                    return AccessDecision(
                        allowed=False,
                        effect=Effect.DENY,
                        reason="Permission boundary denies resource",
                    )

            if boundary.max_permissions:
                if not any(self.abac._matches_pattern(action, p) for p in boundary.max_permissions):
                    return AccessDecision(
                        allowed=False,
                        effect=Effect.DENY,
                        reason="Action not in permission boundary",
                    )

        # 2. Check resource-based policy
        resource_key = f"{resource.type}:{resource.id}"
        resource_policy = self._resource_policies.get(resource_key)

        if resource_policy:
            for statement in resource_policy.statements:
                if self.abac._matches_statement(context, statement):
                    if statement.effect == Effect.DENY:
                        return AccessDecision(
                            allowed=False,
                            effect=Effect.DENY,
                            matched_statement=statement.id,
                            reason="Resource policy denies access",
                        )
                    elif statement.effect == Effect.ALLOW:
                        # Resource policy can grant access
                        return AccessDecision(
                            allowed=True,
                            effect=Effect.ALLOW,
                            matched_statement=statement.id,
                            reason="Resource policy allows access",
                        )

        # 3. Check identity-based policy (ABAC)
        abac_decision = self.abac.evaluate(context)
        if abac_decision.effect == Effect.DENY and abac_decision.matched_policy:
            return abac_decision

        if abac_decision.allowed:
            return abac_decision

        # 4. Check ACL
        acl = self._acls.get(resource_key)
        if acl:
            # Check owner
            if acl.owner == principal.id:
                return AccessDecision(
                    allowed=True,
                    effect=Effect.ALLOW,
                    reason="Principal is resource owner",
                )

            # Check ACL entries
            for entry in acl.entries:
                if entry.get("principal") == principal.id:
                    if action in entry.get("permissions", []):
                        return AccessDecision(
                            allowed=True,
                            effect=Effect.ALLOW,
                            reason="ACL grants permission",
                        )

        # Default deny
        return AccessDecision(
            allowed=False,
            effect=Effect.DENY,
            reason="No policy grants access",
        )

    def create_default_policies(self) -> None:
        """Create default policies for common scenarios."""
        # Admin policy
        admin_policy = Policy(
            id="admin-full-access",
            name="Administrator Full Access",
            description="Full access for administrators",
            statements=[
                PolicyStatement(
                    effect=Effect.ALLOW,
                    actions=["*"],
                    resources=["*"],
                    principals=["role:admin"],
                ),
            ],
        )
        self.abac.register_policy(admin_policy)

        # Read-only policy
        readonly_policy = Policy(
            id="readonly-access",
            name="Read Only Access",
            description="Read-only access to all resources",
            statements=[
                PolicyStatement(
                    effect=Effect.ALLOW,
                    actions=["read", "list"],
                    resources=["*"],
                    principals=["role:viewer"],
                ),
            ],
        )
        self.abac.register_policy(readonly_policy)

        # Organization member policy
        org_member_policy = Policy(
            id="org-member-access",
            name="Organization Member Access",
            description="Standard access for organization members",
            statements=[
                PolicyStatement(
                    effect=Effect.ALLOW,
                    actions=["read", "list", "create", "update"],
                    resources=["ticket:*", "comment:*"],
                    principals=["role:member"],
                ),
                PolicyStatement(
                    effect=Effect.DENY,
                    actions=["delete"],
                    resources=["ticket:*"],
                    principals=["role:member"],
                    conditions=[
                        Condition(
                            type="string_not_equals",
                            key="resource.attributes.owner",
                            values=["${principal.id}"],
                        ),
                    ],
                ),
            ],
        )
        self.abac.register_policy(org_member_policy)

        # Create default roles
        admin_role = Role(
            id="admin",
            name="Administrator",
            description="Full system administrator",
            policies=["admin-full-access"],
        )
        self.abac.register_role(admin_role)

        viewer_role = Role(
            id="viewer",
            name="Viewer",
            description="Read-only access",
            policies=["readonly-access"],
        )
        self.abac.register_role(viewer_role)

        member_role = Role(
            id="member",
            name="Member",
            description="Standard organization member",
            policies=["org-member-access"],
            inherits=["viewer"],
        )
        self.abac.register_role(member_role)


# Global policy engine
policy_engine = PolicyEngine()
policy_engine.create_default_policies()
