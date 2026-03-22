"""
Feature flags and experimentation system with Redis persistence.

Features:
- Persistent storage in Redis for horizontal scaling
- Real-time flag updates across all instances
- Percentage rollouts with sticky bucketing
- User/org targeting
- A/B testing with variants
- Scheduling
- Analytics tracking
"""

import hashlib
import json
import random
from collections.abc import Callable
from datetime import UTC, datetime
from enum import Enum
from typing import Any

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()

# Redis key prefixes
REDIS_PREFIX = "feature_flags"
FLAG_KEY_PREFIX = f"{REDIS_PREFIX}:flag"
OVERRIDE_KEY_PREFIX = f"{REDIS_PREFIX}:override"
ANALYTICS_KEY_PREFIX = f"{REDIS_PREFIX}:analytics"
FLAG_LIST_KEY = f"{REDIS_PREFIX}:all_flags"

# Cache TTL in seconds
FLAG_CACHE_TTL = 60  # 1 minute local cache
ANALYTICS_FLUSH_INTERVAL = 300  # 5 minutes


class FlagType(str, Enum):
    """Types of feature flags."""

    BOOLEAN = "boolean"  # Simple on/off
    PERCENTAGE = "percentage"  # Gradual rollout
    USER_LIST = "user_list"  # Specific users
    ORG_LIST = "org_list"  # Specific organizations
    VARIANT = "variant"  # A/B/n testing


class FlagStatus(str, Enum):
    """Feature flag status."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    ARCHIVED = "archived"


class TargetRule(BaseModel):
    """Rule for targeting specific users/orgs."""

    attribute: str  # user_id, org_id, email, plan, etc.
    operator: str  # eq, neq, in, not_in, contains, starts_with
    value: Any


class Variant(BaseModel):
    """A variant in an A/B test."""

    name: str
    weight: int = 50  # Percentage weight
    payload: dict[str, Any] = Field(default_factory=dict)


class FeatureFlag(BaseModel):
    """
    Feature flag configuration.

    Supports:
    - Boolean toggles
    - Percentage rollouts
    - User/org targeting
    - A/B testing variants
    """

    id: str
    name: str
    description: str = ""
    flag_type: FlagType = FlagType.BOOLEAN
    status: FlagStatus = FlagStatus.INACTIVE

    # Default value
    default_value: bool = False

    # Percentage rollout (0-100)
    percentage: int = 0

    # Targeting rules
    rules: list[TargetRule] = Field(default_factory=list)

    # User/org lists
    enabled_users: list[str] = Field(default_factory=list)
    disabled_users: list[str] = Field(default_factory=list)
    enabled_orgs: list[str] = Field(default_factory=list)
    disabled_orgs: list[str] = Field(default_factory=list)

    # A/B test variants
    variants: list[Variant] = Field(default_factory=list)

    # Metadata
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    created_by: str | None = None
    tags: list[str] = Field(default_factory=list)

    # Scheduling
    start_date: datetime | None = None
    end_date: datetime | None = None


class EvaluationContext(BaseModel):
    """Context for evaluating feature flags."""

    user_id: str | None = None
    org_id: str | None = None
    email: str | None = None
    plan: str | None = None
    environment: str = "production"
    attributes: dict[str, Any] = Field(default_factory=dict)


class EvaluationResult(BaseModel):
    """Result of flag evaluation."""

    flag_id: str
    enabled: bool
    variant: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    reason: str = ""


class RedisFeatureFlagStore:
    """
    Redis-backed storage for feature flags.

    Provides:
    - Persistent flag storage
    - Cross-instance consistency
    - Atomic operations
    - TTL-based local caching
    """

    def __init__(self):
        self._local_cache: dict[str, tuple[FeatureFlag, float]] = {}
        self._redis = None

    async def _get_redis(self):
        """Lazy load Redis connection."""
        if self._redis is None:
            from jiraflow.core.cache import cache

            self._redis = cache
        return self._redis

    def _get_flag_key(self, flag_id: str) -> str:
        """Get Redis key for a flag."""
        return f"{FLAG_KEY_PREFIX}:{flag_id}"

    def _get_override_key(self, flag_id: str) -> str:
        """Get Redis key for flag overrides."""
        return f"{OVERRIDE_KEY_PREFIX}:{flag_id}"

    def _get_analytics_key(self, flag_id: str) -> str:
        """Get Redis key for flag analytics."""
        return f"{ANALYTICS_KEY_PREFIX}:{flag_id}"

    async def save_flag(self, flag: FeatureFlag) -> None:
        """Save a feature flag to Redis."""
        redis = await self._get_redis()
        key = self._get_flag_key(flag.id)

        # Serialize flag to JSON
        flag_data = flag.model_dump(mode="json")
        await redis.set(key, json.dumps(flag_data))

        # Add to flag list
        await redis.sadd(FLAG_LIST_KEY, flag.id)

        # Update local cache
        self._local_cache[flag.id] = (flag, datetime.now(UTC).timestamp())

        logger.debug("flag_saved_to_redis", flag_id=flag.id)

    async def get_flag(self, flag_id: str) -> FeatureFlag | None:
        """Get a feature flag from Redis with local caching."""
        # Check local cache first
        if flag_id in self._local_cache:
            flag, cached_at = self._local_cache[flag_id]
            if datetime.now(UTC).timestamp() - cached_at < FLAG_CACHE_TTL:
                return flag

        # Fetch from Redis
        redis = await self._get_redis()
        key = self._get_flag_key(flag_id)
        data = await redis.get(key)

        if data is None:
            return None

        try:
            flag_data = json.loads(data)
            flag = FeatureFlag(**flag_data)

            # Update local cache
            self._local_cache[flag_id] = (flag, datetime.now(UTC).timestamp())

            return flag
        except (json.JSONDecodeError, ValueError) as e:
            logger.error("flag_deserialization_failed", flag_id=flag_id, error=str(e))
            return None

    async def delete_flag(self, flag_id: str) -> bool:
        """Delete a feature flag from Redis."""
        redis = await self._get_redis()
        key = self._get_flag_key(flag_id)

        # Remove from Redis
        await redis.delete(key)
        await redis.srem(FLAG_LIST_KEY, flag_id)

        # Remove from local cache
        self._local_cache.pop(flag_id, None)

        # Clean up related keys
        await redis.delete(self._get_override_key(flag_id))
        await redis.delete(self._get_analytics_key(flag_id))

        logger.info("flag_deleted", flag_id=flag_id)
        return True

    async def list_flags(self) -> list[str]:
        """List all flag IDs."""
        redis = await self._get_redis()
        flag_ids = await redis.smembers(FLAG_LIST_KEY)
        return list(flag_ids) if flag_ids else []

    async def set_override(self, flag_id: str, user_id: str, value: bool) -> None:
        """Set a user override for a flag."""
        redis = await self._get_redis()
        key = self._get_override_key(flag_id)
        await redis.hset(key, user_id, "1" if value else "0")

    async def get_override(self, flag_id: str, user_id: str) -> bool | None:
        """Get a user override for a flag."""
        redis = await self._get_redis()
        key = self._get_override_key(flag_id)
        value = await redis.hget(key, user_id)

        if value is None:
            return None
        return value == "1"

    async def remove_override(self, flag_id: str, user_id: str) -> None:
        """Remove a user override for a flag."""
        redis = await self._get_redis()
        key = self._get_override_key(flag_id)
        await redis.hdel(key, user_id)

    async def increment_analytics(self, flag_id: str, variant: str) -> None:
        """Increment analytics counter for a variant."""
        redis = await self._get_redis()
        key = self._get_analytics_key(flag_id)
        await redis.hincrby(key, variant, 1)

    async def get_analytics(self, flag_id: str) -> dict[str, int]:
        """Get analytics for a flag."""
        redis = await self._get_redis()
        key = self._get_analytics_key(flag_id)
        data = await redis.hgetall(key)

        if not data:
            return {}

        return {k: int(v) for k, v in data.items()}

    def invalidate_cache(self, flag_id: str | None = None) -> None:
        """Invalidate local cache."""
        if flag_id:
            self._local_cache.pop(flag_id, None)
        else:
            self._local_cache.clear()


class FeatureFlagManager:
    """
    Feature flag management and evaluation with Redis persistence.

    Features:
    - Persistent storage in Redis
    - Real-time flag updates
    - Percentage rollouts with sticky bucketing
    - User/org targeting
    - A/B testing with variants
    - Scheduling
    - Analytics
    """

    def __init__(self, store: RedisFeatureFlagStore | None = None):
        self._store = store or RedisFeatureFlagStore()
        # Local fallback for when Redis is unavailable
        self._fallback_flags: dict[str, FeatureFlag] = {}
        self._use_fallback = False

    async def _get_flag(self, flag_id: str) -> FeatureFlag | None:
        """Get flag from store with fallback."""
        if self._use_fallback:
            return self._fallback_flags.get(flag_id)

        try:
            flag = await self._store.get_flag(flag_id)
            if flag:
                # Keep fallback updated
                self._fallback_flags[flag_id] = flag
            return flag
        except Exception as e:
            logger.warning("redis_unavailable_using_fallback", error=str(e))
            self._use_fallback = True
            return self._fallback_flags.get(flag_id)

    async def create_flag(self, flag: FeatureFlag) -> FeatureFlag:
        """Create a new feature flag."""
        flag.created_at = datetime.now(UTC)
        flag.updated_at = datetime.now(UTC)

        try:
            await self._store.save_flag(flag)
            self._fallback_flags[flag.id] = flag
            self._use_fallback = False
        except Exception as e:
            logger.warning("redis_save_failed_using_fallback", error=str(e))
            self._fallback_flags[flag.id] = flag
            self._use_fallback = True

        logger.info(
            "feature_flag_created",
            flag_id=flag.id,
            flag_type=flag.flag_type.value,
        )

        return flag

    async def update_flag(self, flag_id: str, updates: dict[str, Any]) -> FeatureFlag:
        """Update a feature flag."""
        flag = await self._get_flag(flag_id)

        if not flag:
            raise ValueError(f"Flag not found: {flag_id}")

        # Apply updates
        for key, value in updates.items():
            if hasattr(flag, key):
                setattr(flag, key, value)
        flag.updated_at = datetime.now(UTC)

        # Save updated flag
        try:
            await self._store.save_flag(flag)
            self._use_fallback = False
        except Exception as e:
            logger.warning("redis_update_failed", error=str(e))

        self._fallback_flags[flag_id] = flag

        logger.info("feature_flag_updated", flag_id=flag_id)

        return flag

    async def get_flag(self, flag_id: str) -> FeatureFlag | None:
        """Get a feature flag by ID."""
        return await self._get_flag(flag_id)

    async def delete_flag(self, flag_id: str) -> bool:
        """Delete a feature flag."""
        try:
            await self._store.delete_flag(flag_id)
        except Exception as e:
            logger.warning("redis_delete_failed", error=str(e))

        self._fallback_flags.pop(flag_id, None)
        return True

    async def list_flags(
        self,
        status: FlagStatus | None = None,
        tags: list[str] | None = None,
    ) -> list[FeatureFlag]:
        """List all feature flags with optional filtering."""
        try:
            flag_ids = await self._store.list_flags()
            self._use_fallback = False
        except Exception:
            flag_ids = list(self._fallback_flags.keys())

        flags = []
        for flag_id in flag_ids:
            flag = await self._get_flag(flag_id)
            if flag:
                flags.append(flag)

        if status:
            flags = [f for f in flags if f.status == status]

        if tags:
            flags = [f for f in flags if any(t in f.tags for t in tags)]

        return flags

    async def evaluate(
        self,
        flag_id: str,
        context: EvaluationContext,
    ) -> EvaluationResult:
        """
        Evaluate a feature flag for a given context.

        Returns whether the flag is enabled and any variant/payload.
        """
        flag = await self._get_flag(flag_id)

        if not flag:
            return EvaluationResult(
                flag_id=flag_id,
                enabled=False,
                reason="Flag not found",
            )

        # Check status
        if flag.status != FlagStatus.ACTIVE:
            return EvaluationResult(
                flag_id=flag_id,
                enabled=flag.default_value,
                reason=f"Flag is {flag.status.value}",
            )

        # Check scheduling
        now = datetime.now(UTC)
        if flag.start_date and now < flag.start_date:
            return EvaluationResult(
                flag_id=flag_id,
                enabled=flag.default_value,
                reason="Flag not yet started",
            )
        if flag.end_date and now > flag.end_date:
            return EvaluationResult(
                flag_id=flag_id,
                enabled=flag.default_value,
                reason="Flag has ended",
            )

        # Check overrides
        if context.user_id:
            try:
                override = await self._store.get_override(flag_id, context.user_id)
                if override is not None:
                    return EvaluationResult(
                        flag_id=flag_id,
                        enabled=override,
                        reason="User override",
                    )
            except Exception:
                pass  # Continue without override check

        # Check disabled lists first
        if context.user_id and context.user_id in flag.disabled_users:
            return EvaluationResult(
                flag_id=flag_id,
                enabled=False,
                reason="User in disabled list",
            )
        if context.org_id and context.org_id in flag.disabled_orgs:
            return EvaluationResult(
                flag_id=flag_id,
                enabled=False,
                reason="Org in disabled list",
            )

        # Check enabled lists
        if context.user_id and context.user_id in flag.enabled_users:
            return EvaluationResult(
                flag_id=flag_id,
                enabled=True,
                reason="User in enabled list",
            )
        if context.org_id and context.org_id in flag.enabled_orgs:
            return EvaluationResult(
                flag_id=flag_id,
                enabled=True,
                reason="Org in enabled list",
            )

        # Check targeting rules
        if flag.rules:
            for rule in flag.rules:
                if self._evaluate_rule(rule, context):
                    return EvaluationResult(
                        flag_id=flag_id,
                        enabled=True,
                        reason=f"Rule match: {rule.attribute}",
                    )

        # Evaluate by type
        if flag.flag_type == FlagType.BOOLEAN:
            return EvaluationResult(
                flag_id=flag_id,
                enabled=flag.default_value,
                reason="Boolean default",
            )

        elif flag.flag_type == FlagType.PERCENTAGE:
            enabled = self._evaluate_percentage(flag, context)
            return EvaluationResult(
                flag_id=flag_id,
                enabled=enabled,
                reason=f"Percentage rollout ({flag.percentage}%)",
            )

        elif flag.flag_type == FlagType.VARIANT:
            variant = self._select_variant(flag, context)
            if variant:
                await self._track_variant(flag_id, variant.name)
                return EvaluationResult(
                    flag_id=flag_id,
                    enabled=True,
                    variant=variant.name,
                    payload=variant.payload,
                    reason="Variant selected",
                )

        return EvaluationResult(
            flag_id=flag_id,
            enabled=flag.default_value,
            reason="Default fallback",
        )

    def _evaluate_rule(self, rule: TargetRule, context: EvaluationContext) -> bool:
        """Evaluate a single targeting rule."""
        value = context.attributes.get(rule.attribute)
        if value is None:
            value = getattr(context, rule.attribute, None)

        if value is None:
            return False

        if rule.operator == "eq":
            return value == rule.value
        elif rule.operator == "neq":
            return value != rule.value
        elif rule.operator == "in":
            return value in rule.value
        elif rule.operator == "not_in":
            return value not in rule.value
        elif rule.operator == "contains":
            return rule.value in str(value)
        elif rule.operator == "starts_with":
            return str(value).startswith(rule.value)
        elif rule.operator == "gt":
            return value > rule.value
        elif rule.operator == "gte":
            return value >= rule.value
        elif rule.operator == "lt":
            return value < rule.value
        elif rule.operator == "lte":
            return value <= rule.value

        return False

    def _evaluate_percentage(
        self,
        flag: FeatureFlag,
        context: EvaluationContext,
    ) -> bool:
        """
        Evaluate percentage rollout with sticky bucketing.

        Uses consistent hashing to ensure same user gets same result.
        """
        # Create stable hash from user/org ID
        identifier = context.user_id or context.org_id or str(random.random())
        hash_input = f"{flag.id}:{identifier}"
        hash_value = int(hashlib.md5(hash_input.encode()).hexdigest(), 16)
        bucket = hash_value % 100

        return bucket < flag.percentage

    def _select_variant(
        self,
        flag: FeatureFlag,
        context: EvaluationContext,
    ) -> Variant | None:
        """
        Select a variant for A/B testing.

        Uses weighted random selection with sticky bucketing.
        """
        if not flag.variants:
            return None

        # Create stable bucket
        identifier = context.user_id or context.org_id or str(random.random())
        hash_input = f"{flag.id}:variant:{identifier}"
        hash_value = int(hashlib.md5(hash_input.encode()).hexdigest(), 16)
        bucket = hash_value % 100

        # Select variant based on weight
        cumulative = 0
        for variant in flag.variants:
            cumulative += variant.weight
            if bucket < cumulative:
                return variant

        return flag.variants[-1] if flag.variants else None

    async def _track_variant(self, flag_id: str, variant_name: str) -> None:
        """Track variant selection for analytics."""
        try:
            await self._store.increment_analytics(flag_id, variant_name)
        except Exception as e:
            logger.debug("analytics_tracking_failed", flag_id=flag_id, error=str(e))

    async def set_override(
        self,
        flag_id: str,
        user_id: str,
        value: bool,
    ) -> None:
        """Set a user-specific override for a flag."""
        try:
            await self._store.set_override(flag_id, user_id, value)
        except Exception as e:
            logger.warning("override_set_failed", error=str(e))

        logger.info(
            "flag_override_set",
            flag_id=flag_id,
            user_id=user_id,
            value=value,
        )

    async def remove_override(self, flag_id: str, user_id: str) -> None:
        """Remove a user-specific override."""
        try:
            await self._store.remove_override(flag_id, user_id)
        except Exception as e:
            logger.warning("override_remove_failed", error=str(e))

    async def get_analytics(self, flag_id: str) -> dict[str, int]:
        """Get variant analytics for a flag."""
        try:
            return await self._store.get_analytics(flag_id)
        except Exception:
            return {}

    def invalidate_cache(self, flag_id: str | None = None) -> None:
        """Invalidate flag cache (useful after external updates)."""
        self._store.invalidate_cache(flag_id)


def feature_flag(flag_id: str, default: bool = False):
    """
    Decorator to conditionally execute function based on feature flag.

    Usage:
        @feature_flag("new_algorithm")
        def calculate_score(ticket):
            # New implementation
            ...
    """

    def decorator(func: Callable) -> Callable:
        async def wrapper(*args, **kwargs):
            # Extract context from kwargs or args
            context = kwargs.get("context") or EvaluationContext()

            result = await feature_flags.evaluate(flag_id, context)

            if result.enabled:
                return await func(*args, **kwargs)
            else:
                logger.debug(
                    "feature_flag_disabled",
                    flag_id=flag_id,
                    function=func.__name__,
                )
                return default

        return wrapper

    return decorator


# Global feature flag manager with Redis persistence
feature_flags = FeatureFlagManager()
