"""
Enterprise Configuration Management
Supports environment-based config with validation and secrets management.
"""

from functools import lru_cache
from typing import Literal

from dotenv import load_dotenv
from pydantic import AliasChoices, Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Load .env file into os.environ so all settings classes can see it
load_dotenv()


class DatabaseSettings(BaseSettings):
    """Database connection settings."""

    model_config = SettingsConfigDict(
        env_prefix="DB_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    url: SecretStr = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/jiraflow",
        description="PostgreSQL connection string",
    )
    pool_size: int = Field(default=20, ge=5, le=100)
    max_overflow: int = Field(default=10, ge=0, le=50)
    echo: bool = Field(default=False, description="Log SQL queries")
    pool_timeout: float = Field(default=30.0, description="Connection pool timeout in seconds")
    pool_recycle: int = Field(default=1800, description="Recycle connections after N seconds")


class RedisSettings(BaseSettings):
    """Redis connection settings."""

    model_config = SettingsConfigDict(
        env_prefix="REDIS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    url: SecretStr = Field(
        default="redis://localhost:6379/0",
        description="Redis connection string",
    )
    max_connections: int = Field(default=50, ge=10, le=200)


class AuthSettings(BaseSettings):
    """Authentication and authorization settings."""

    model_config = SettingsConfigDict(env_prefix="AUTH_")

    # JWT Settings
    jwt_secret_key: SecretStr = Field(..., description="JWT signing key (min 32 chars)")
    jwt_algorithm: str = Field(default="HS256")
    access_token_expire_minutes: int = Field(default=30, ge=5, le=1440)
    refresh_token_expire_days: int = Field(default=7, ge=1, le=90)

    @field_validator("jwt_secret_key", mode="after")
    @classmethod
    def validate_jwt_secret(cls, v: SecretStr) -> SecretStr:
        """Validate JWT secret meets minimum security requirements."""
        secret = v.get_secret_value()

        # Check minimum length
        if len(secret) < 32:
            raise ValueError("JWT secret key must be at least 32 characters")

        # Check it's not a known weak secret
        weak_secrets = {
            "dev-secret-change-in-production",
            "change-me-in-production",
            "secret",
            "password",
            "12345678901234567890123456789012",
        }
        if secret.lower() in weak_secrets:
            raise ValueError("JWT secret key is too weak - use a cryptographically random value")

        return v

    # SAML Settings (Enterprise SSO)
    saml_enabled: bool = Field(default=False)
    saml_idp_entity_id: str | None = Field(default=None)
    saml_idp_sso_url: str | None = Field(default=None)
    saml_idp_slo_url: str | None = Field(default=None)
    saml_idp_x509_cert: str | None = Field(default=None)
    saml_sp_entity_id: str | None = Field(default=None)

    # OIDC Settings (Enterprise SSO)
    oidc_enabled: bool = Field(default=False)
    oidc_client_id: str | None = Field(default=None)
    oidc_client_secret: SecretStr | None = Field(default=None)
    oidc_issuer_url: str | None = Field(default=None)
    oidc_scopes: list[str] = Field(default=["openid", "email", "profile"])

    # OAuth2 Providers
    google_oauth_enabled: bool = Field(default=False)
    google_client_id: str | None = Field(default=None)
    google_client_secret: SecretStr | None = Field(default=None)

    github_oauth_enabled: bool = Field(default=False)
    github_client_id: str | None = Field(default=None)
    github_client_secret: SecretStr | None = Field(default=None)

    # Security
    password_min_length: int = Field(default=12, ge=8, le=128)
    mfa_enabled: bool = Field(default=False)
    session_timeout_minutes: int = Field(default=480, ge=30, le=1440)
    max_login_attempts: int = Field(default=5, ge=3, le=20)
    lockout_duration_minutes: int = Field(default=30, ge=5, le=1440)


class JiraSettings(BaseSettings):
    """Jira integration settings."""

    model_config = SettingsConfigDict(env_prefix="JIRA_")

    # OAuth 2.0 (3LO)
    client_id: str | None = Field(default=None)
    client_secret: SecretStr | None = Field(default=None)
    auth_url: str = Field(default="https://auth.atlassian.com/authorize")
    token_url: str = Field(default="https://auth.atlassian.com/oauth/token")
    api_base_url: str = Field(default="https://api.atlassian.com")

    # Polling
    poll_interval_seconds: int = Field(default=60, ge=30, le=600)
    webhook_secret: SecretStr | None = Field(default=None)

    # Rate limits
    rate_limit_requests_per_second: int = Field(default=10, ge=1, le=100)


class GitHubSettings(BaseSettings):
    """GitHub integration settings."""

    model_config = SettingsConfigDict(env_prefix="GITHUB_")

    # GitHub App
    app_id: int | None = Field(default=None)
    app_private_key: SecretStr | None = Field(default=None)
    webhook_secret: SecretStr | None = Field(default=None)

    # API
    api_base_url: str = Field(default="https://api.github.com")


class AISettings(BaseSettings):
    """AI model settings."""

    model_config = SettingsConfigDict(env_prefix="AI_")

    # Anthropic
    anthropic_api_key: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("AI_ANTHROPIC_API_KEY", "ANTHROPIC_API_KEY"),
    )
    anthropic_model: str = Field(default="claude-sonnet-4-20250514")
    anthropic_max_tokens: int = Field(default=8192, ge=1024, le=200000)

    # OpenAI (fallback)
    openai_api_key: SecretStr | None = Field(default=None)
    openai_model: str = Field(default="gpt-4o")

    # Triage
    triage_model: str = Field(default="claude-haiku-3-5-latest")
    triage_temperature: float = Field(default=0.1, ge=0.0, le=1.0)

    # Agent execution
    agent_timeout_minutes: int = Field(default=30, ge=5, le=120)
    agent_max_retries: int = Field(default=3, ge=1, le=10)


class BillingSettings(BaseSettings):
    """Subscription and billing settings."""

    # `validation_alias` lets us accept multiple env var names.
    # `populate_by_name=True` keeps the model ergonomic in code/tests where we
    # want to instantiate via field names (e.g. stripe_secret_key=...).
    model_config = SettingsConfigDict(env_prefix="BILLING_", populate_by_name=True)

    # NOTE: We accept both the BILLING_* names (preferred; matches env_prefix)
    # and legacy STRIPE_* names for compatibility with older deploy configs.
    stripe_secret_key: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("BILLING_STRIPE_SECRET_KEY", "STRIPE_SECRET_KEY"),
    )
    stripe_publishable_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "BILLING_STRIPE_PUBLISHABLE_KEY",
            "STRIPE_PUBLISHABLE_KEY",
        ),
    )
    stripe_webhook_secret: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "BILLING_STRIPE_WEBHOOK_SECRET",
            "STRIPE_WEBHOOK_SECRET",
        ),
    )

    # Stripe Price IDs (set these in your environment)
    stripe_price_free_monthly: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "BILLING_STRIPE_PRICE_FREE_MONTHLY",
            "STRIPE_PRICE_FREE_MONTHLY",
            "STRIPE_PRICE_FREE",
        ),
    )
    stripe_price_starter_monthly: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "BILLING_STRIPE_PRICE_STARTER_MONTHLY",
            "STRIPE_PRICE_STARTER_MONTHLY",
        ),
    )
    stripe_price_starter_annual: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "BILLING_STRIPE_PRICE_STARTER_ANNUAL",
            "STRIPE_PRICE_STARTER_ANNUAL",
        ),
    )
    stripe_price_pro_monthly: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "BILLING_STRIPE_PRICE_PRO_MONTHLY",
            "STRIPE_PRICE_PRO_MONTHLY",
        ),
    )
    stripe_price_pro_annual: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "BILLING_STRIPE_PRICE_PRO_ANNUAL",
            "STRIPE_PRICE_PRO_ANNUAL",
        ),
    )
    stripe_price_team_monthly: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "BILLING_STRIPE_PRICE_TEAM_MONTHLY",
            "STRIPE_PRICE_TEAM_MONTHLY",
        ),
    )
    stripe_price_team_annual: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "BILLING_STRIPE_PRICE_TEAM_ANNUAL",
            "STRIPE_PRICE_TEAM_ANNUAL",
        ),
    )

    # Plans (in cents)
    starter_price_monthly: int = Field(default=9900)  # $99
    pro_price_monthly: int = Field(default=19900)  # $199
    team_price_monthly: int = Field(default=29900)  # $299
    enterprise_price_custom: bool = Field(default=True)

    # Limits
    starter_tickets_per_month: int = Field(default=100)
    starter_repos: int = Field(default=3)
    pro_tickets_per_month: int = Field(default=300)
    pro_repos: int = Field(default=5)
    team_tickets_per_month: int = Field(default=500)
    team_repos: int = Field(default=10)

    @model_validator(mode="after")
    def validate_stripe_config(self) -> "BillingSettings":
        """Fail fast if billing is configured but required Stripe keys are missing.

        We treat billing as "enabled" if any Stripe-related value is set.
        """

        stripe_fields_present = any(
            [
                self.stripe_secret_key,
                self.stripe_publishable_key,
                self.stripe_webhook_secret,
                self.stripe_price_free_monthly,
                self.stripe_price_starter_monthly,
                self.stripe_price_starter_annual,
                self.stripe_price_pro_monthly,
                self.stripe_price_pro_annual,
                self.stripe_price_team_monthly,
                self.stripe_price_team_annual,
            ]
        )

        if not stripe_fields_present:
            return self

        missing: list[str] = []
        if not self.stripe_secret_key:
            missing.append("BILLING_STRIPE_SECRET_KEY")

        # Stripe publishable key is used by the frontend only (for Checkout / Elements).
        # The backend can operate without it (e.g., for webhook handling + customer portal).
        if not self.stripe_webhook_secret:
            missing.append("BILLING_STRIPE_WEBHOOK_SECRET")

        if missing:
            raise ValueError(
                "Billing appears enabled but required Stripe settings are missing: "
                + ", ".join(missing)
            )

        return self


class Settings(BaseSettings):
    """Main application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
        # Allow convenient comma-separated env vars for list fields like ALLOWED_ORIGINS
        # and avoid JSON-decoding errors when operators provide a plain string.
        env_parse_delimiter=",",
        enable_decoding=False,
    )

    # Application
    app_name: str = Field(default="JiraFlow Agent")
    app_version: str = Field(default="0.1.0")
    build_sha: str | None = Field(
        default=None,
        description="Build/commit identifier for debugging deployments",
        validation_alias=AliasChoices(
            "BUILD_SHA",
            "COMMIT_SHA",
            "GIT_SHA",
            "RAILWAY_GIT_COMMIT_SHA",
            "VERCEL_GIT_COMMIT_SHA",
        ),
    )
    environment: Literal["development", "staging", "production"] = Field(default="development")
    debug: bool = Field(default=False)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = Field(default="INFO")

    # Server
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000, ge=1, le=65535)
    allowed_origins: list[str] = Field(default=["http://localhost:3000", "http://localhost:8000"])

    # Safety / Ops
    allow_insecure_webhooks: bool = Field(
        default=False,
        description=(
            "Allow starting in production even if webhook secrets are missing. "
            "This should only be used for one-off debugging; the correct fix is to set "
            "JIRA_WEBHOOK_SECRET and GITHUB_WEBHOOK_SECRET."
        ),
        validation_alias=AliasChoices(
            "ALLOW_INSECURE_WEBHOOKS",
            "WEBHOOKS_ALLOW_INSECURE",
        ),
    )

    # Subsystems
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    redis: RedisSettings = Field(default_factory=RedisSettings)
    auth: AuthSettings = Field(default_factory=AuthSettings)
    jira: JiraSettings = Field(default_factory=JiraSettings)
    github: GitHubSettings = Field(default_factory=GitHubSettings)
    ai: AISettings = Field(default_factory=AISettings)
    billing: BillingSettings = Field(default_factory=BillingSettings)

    # Feature Flags
    feature_ai_triage: bool = Field(default=True)
    feature_auto_dispatch: bool = Field(default=True)
    feature_human_review_required: bool = Field(default=True)
    feature_slack_notifications: bool = Field(default=False)
    feature_teams_notifications: bool = Field(default=False)

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def parse_origins(cls, v: str | list[str]) -> list[str]:
        """Parse allowed origins from env.

        Accepts either a comma-separated string (common for env vars) or a list.
        Filters out empty entries so values like "" or ",," don't produce invalid origins.
        """
        if isinstance(v, str):
            parts = [origin.strip() for origin in v.split(",")]
            return [p for p in parts if p]
        # Defensive: pydantic may pass list/tuple; normalize + drop blanks
        return [str(p).strip() for p in v if str(p).strip()]


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
