"""
Configuration management with validation and multiple sources.
"""

import os
import re
from datetime import UTC, datetime
from enum import Enum
from functools import lru_cache
from pathlib import Path
from typing import Any, Generic, TypeVar

import structlog
import yaml
from pydantic import BaseModel, Field, ValidationError

logger = structlog.get_logger()

T = TypeVar("T")


class Environment(str, Enum):
    """Application environments."""

    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    TESTING = "testing"


class ConfigSource(str, Enum):
    """Configuration sources."""

    DEFAULT = "default"
    FILE = "file"
    ENVIRONMENT = "environment"
    SECRET = "secret"
    REMOTE = "remote"


class ConfigValue(BaseModel, Generic[T]):
    """A configuration value with metadata."""

    key: str
    value: Any
    source: ConfigSource
    loaded_at: datetime = Field(default_factory=datetime.utcnow)
    encrypted: bool = False
    sensitive: bool = False


class ConfigValidationError(Exception):
    """Raised when configuration validation fails."""

    def __init__(self, errors: list[dict[str, Any]]):
        self.errors = errors
        super().__init__(f"Configuration validation failed: {len(errors)} errors")


class ConfigSchema(BaseModel):
    """Base schema for configuration validation."""

    pass


class DatabaseConfig(ConfigSchema):
    """Database configuration schema."""

    host: str = "localhost"
    port: int = 5432
    database: str = "jiraflow"
    username: str = "jiraflow"
    password: str = ""
    pool_size: int = 10
    max_overflow: int = 20
    echo: bool = False
    ssl_mode: str = "prefer"


class RedisConfig(ConfigSchema):
    """Redis configuration schema."""

    host: str = "localhost"
    port: int = 6379
    database: int = 0
    password: str | None = None
    ssl: bool = False
    pool_size: int = 10


class JiraConfig(ConfigSchema):
    """Jira integration configuration."""

    base_url: str = ""
    client_id: str = ""
    client_secret: str = ""
    webhook_secret: str = ""


class GitHubConfig(ConfigSchema):
    """GitHub integration configuration."""

    app_id: str = ""
    private_key: str = ""
    webhook_secret: str = ""
    client_id: str = ""
    client_secret: str = ""


class AIConfig(ConfigSchema):
    """AI/ML configuration."""

    anthropic_api_key: str = ""
    openai_api_key: str = ""
    model_name: str = "claude-sonnet-4-20250514"
    max_tokens: int = 4096
    temperature: float = 0.7


class BillingConfig(ConfigSchema):
    """Billing configuration."""

    stripe_api_key: str = ""
    stripe_webhook_secret: str = ""
    stripe_price_id_starter: str = ""
    stripe_price_id_pro: str = ""
    stripe_price_id_enterprise: str = ""


class ServerConfig(ConfigSchema):
    """Server configuration."""

    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 4
    debug: bool = False
    reload: bool = False
    cors_origins: list[str] = Field(default_factory=lambda: ["*"])


class LoggingConfig(ConfigSchema):
    """Logging configuration."""

    level: str = "INFO"
    format: str = "json"
    output: str = "stdout"
    file_path: str | None = None


class AppConfig(ConfigSchema):
    """Complete application configuration."""

    environment: Environment = Environment.DEVELOPMENT
    app_name: str = "JiraFlow"
    version: str = "0.1.0"
    secret_key: str = ""

    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    redis: RedisConfig = Field(default_factory=RedisConfig)
    jira: JiraConfig = Field(default_factory=JiraConfig)
    github: GitHubConfig = Field(default_factory=GitHubConfig)
    ai: AIConfig = Field(default_factory=AIConfig)
    billing: BillingConfig = Field(default_factory=BillingConfig)
    server: ServerConfig = Field(default_factory=ServerConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)


class ConfigManager:
    """
    Configuration management system.

    Features:
    - Multiple source support (files, env, secrets)
    - Schema validation with Pydantic
    - Environment-specific configs
    - Secret masking in logs
    - Hot reload support
    - Config change notifications
    """

    SENSITIVE_KEYS = {
        "password",
        "secret",
        "key",
        "token",
        "credential",
        "api_key",
        "private_key",
        "client_secret",
    }

    def __init__(
        self,
        config_dir: str | Path = "config",
        env_prefix: str = "JIRAFLOW_",
    ):
        self.config_dir = Path(config_dir)
        self.env_prefix = env_prefix
        self._config: AppConfig | None = None
        self._values: dict[str, ConfigValue] = {}
        self._watchers: list[Any] = []
        self._loaded_at: datetime | None = None

    def _is_sensitive(self, key: str) -> bool:
        """Check if a key contains sensitive data."""
        key_lower = key.lower()
        return any(s in key_lower for s in self.SENSITIVE_KEYS)

    def _mask_value(self, value: Any) -> str:
        """Mask sensitive value for logging."""
        if isinstance(value, str) and len(value) > 4:
            return f"{value[:2]}***{value[-2:]}"
        return "***"

    def _env_to_key(self, env_var: str) -> str:
        """Convert environment variable to config key."""
        # JIRAFLOW_DATABASE__HOST -> database.host
        key = env_var.replace(self.env_prefix, "").lower()
        key = key.replace("__", ".")
        return key

    def _key_to_env(self, key: str) -> str:
        """Convert config key to environment variable."""
        # database.host -> JIRAFLOW_DATABASE__HOST
        env_var = key.replace(".", "__").upper()
        return f"{self.env_prefix}{env_var}"

    def _load_yaml(self, filepath: Path) -> dict[str, Any]:
        """Load configuration from YAML file."""
        if not filepath.exists():
            return {}

        with open(filepath) as f:
            data = yaml.safe_load(f) or {}

        logger.debug("config_file_loaded", filepath=str(filepath))
        return data

    def _load_env(self) -> dict[str, Any]:
        """Load configuration from environment variables."""
        config = {}

        for key, value in os.environ.items():
            if not key.startswith(self.env_prefix):
                continue

            config_key = self._env_to_key(key)

            # Try to parse as JSON for complex types
            if value.startswith("[") or value.startswith("{"):
                try:
                    import json

                    value = json.loads(value)
                except:
                    pass
            # Parse booleans
            elif value.lower() in ("true", "false"):
                value = value.lower() == "true"
            # Parse integers
            elif value.isdigit():
                value = int(value)
            # Parse floats
            elif re.match(r"^\d+\.\d+$", value):
                value = float(value)

            # Set nested value
            parts = config_key.split(".")
            current = config
            for part in parts[:-1]:
                current = current.setdefault(part, {})
            current[parts[-1]] = value

            self._values[config_key] = ConfigValue(
                key=config_key,
                value=value if not self._is_sensitive(config_key) else self._mask_value(value),
                source=ConfigSource.ENVIRONMENT,
                sensitive=self._is_sensitive(config_key),
            )

        return config

    def _deep_merge(self, base: dict, override: dict) -> dict:
        """Deep merge two dictionaries."""
        result = base.copy()

        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value

        return result

    def load(self, environment: Environment | None = None) -> AppConfig:
        """
        Load configuration from all sources.

        Priority (highest wins):
        1. Environment variables
        2. Environment-specific file (e.g., config/production.yaml)
        3. Base config file (config/base.yaml)
        4. Defaults
        """
        # Detect environment
        if environment is None:
            env_str = os.environ.get(f"{self.env_prefix}ENVIRONMENT", "development")
            environment = Environment(env_str.lower())

        # Load base config
        base_config = self._load_yaml(self.config_dir / "base.yaml")

        # Load environment-specific config
        env_config = self._load_yaml(self.config_dir / f"{environment.value}.yaml")

        # Load from environment variables
        env_vars = self._load_env()

        # Merge configs
        merged = self._deep_merge(base_config, env_config)
        merged = self._deep_merge(merged, env_vars)
        merged["environment"] = environment.value

        # Validate and create config object
        try:
            self._config = AppConfig(**merged)
        except ValidationError as e:
            errors = [
                {"field": ".".join(str(x) for x in err["loc"]), "message": err["msg"]}
                for err in e.errors()
            ]
            raise ConfigValidationError(errors)

        self._loaded_at = datetime.now(UTC)

        logger.info(
            "config_loaded",
            environment=environment.value,
            sources=["defaults", "base.yaml", f"{environment.value}.yaml", "environment"],
        )

        return self._config

    @property
    def config(self) -> AppConfig:
        """Get current configuration."""
        if self._config is None:
            self.load()
        return self._config

    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value by key."""
        parts = key.split(".")
        value = self.config

        for part in parts:
            if hasattr(value, part):
                value = getattr(value, part)
            elif isinstance(value, dict) and part in value:
                value = value[part]
            else:
                return default

        return value

    def set(self, key: str, value: Any) -> None:
        """Set a configuration value (runtime only)."""
        parts = key.split(".")
        obj = self.config

        for part in parts[:-1]:
            obj = getattr(obj, part)

        setattr(obj, parts[-1], value)

        self._values[key] = ConfigValue(
            key=key,
            value=value if not self._is_sensitive(key) else self._mask_value(value),
            source=ConfigSource.DEFAULT,
            sensitive=self._is_sensitive(key),
        )

        # Notify watchers
        for watcher in self._watchers:
            try:
                watcher(key, value)
            except Exception as e:
                logger.error("config_watcher_error", error=str(e))

    def watch(self, callback: Any) -> None:
        """Register a callback for config changes."""
        self._watchers.append(callback)

    def validate(self) -> list[dict[str, Any]]:
        """Validate current configuration."""
        errors = []

        # Check required values
        required_for_production = [
            "secret_key",
            "database.password",
            "jira.client_id",
            "jira.client_secret",
            "github.app_id",
            "github.private_key",
            "ai.anthropic_api_key",
        ]

        if self.config.environment == Environment.PRODUCTION:
            for key in required_for_production:
                value = self.get(key)
                if not value:
                    errors.append(
                        {
                            "field": key,
                            "message": f"Required in production: {key}",
                        }
                    )

        # Check for insecure defaults
        if self.config.environment == Environment.PRODUCTION:
            if self.config.server.debug:
                errors.append(
                    {
                        "field": "server.debug",
                        "message": "Debug mode should be disabled in production",
                    }
                )

            if "*" in self.config.server.cors_origins:
                errors.append(
                    {
                        "field": "server.cors_origins",
                        "message": "Wildcard CORS should not be used in production",
                    }
                )

        return errors

    def export(self, mask_sensitive: bool = True) -> dict[str, Any]:
        """Export configuration as dictionary."""
        data = self.config.model_dump()

        if mask_sensitive:

            def mask_dict(d: dict, path: str = ""):
                for key, value in d.items():
                    full_key = f"{path}.{key}" if path else key
                    if isinstance(value, dict):
                        mask_dict(value, full_key)
                    elif self._is_sensitive(full_key):
                        d[key] = self._mask_value(value)

            mask_dict(data)

        return data

    def generate_env_template(self) -> str:
        """Generate environment variable template."""
        lines = ["# JiraFlow Configuration", "# Generated template", ""]

        def add_fields(schema: type, prefix: str = ""):
            for field_name, field_info in schema.model_fields.items():
                full_key = f"{prefix}{field_name}" if prefix else field_name
                env_var = self._key_to_env(full_key)

                annotation = field_info.annotation
                if hasattr(annotation, "model_fields"):
                    lines.append(f"# {field_name.replace('_', ' ').title()}")
                    add_fields(annotation, f"{full_key}.")
                    lines.append("")
                else:
                    default = field_info.default
                    if default is None or default == "":
                        default = ""
                    sensitive = self._is_sensitive(full_key)
                    comment = " # SENSITIVE" if sensitive else ""
                    lines.append(f"{env_var}={default}{comment}")

        add_fields(AppConfig)
        return "\n".join(lines)

    def get_status(self) -> dict[str, Any]:
        """Get configuration status."""
        return {
            "environment": self.config.environment.value if self._config else None,
            "loaded_at": self._loaded_at.isoformat() if self._loaded_at else None,
            "config_dir": str(self.config_dir),
            "values_count": len(self._values),
            "validation_errors": self.validate() if self._config else [],
        }


# Global config manager
config_manager = ConfigManager()


@lru_cache
def get_config() -> AppConfig:
    """Get cached configuration."""
    return config_manager.load()
