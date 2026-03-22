"""Tests for BillingSettings validation.

These tests intentionally focus on what the *backend* requires to operate.
Stripe publishable key is a frontend-only concern, so it should not be required
for backend settings validation.
"""

from pydantic import SecretStr
import pytest

from jiraflow.core.config import BillingSettings


def test_billing_settings_does_not_require_publishable_key() -> None:
    settings = BillingSettings(
        stripe_secret_key=SecretStr("sk_test_123"),
        stripe_webhook_secret=SecretStr("whsec_123"),
        stripe_publishable_key=None,
    )

    assert settings.stripe_publishable_key is None


def test_billing_settings_requires_webhook_secret_when_secret_key_present() -> None:
    with pytest.raises(ValueError, match="BILLING_STRIPE_WEBHOOK_SECRET"):
        BillingSettings(
            stripe_secret_key=SecretStr("sk_test_123"),
            stripe_webhook_secret=None,
        )
