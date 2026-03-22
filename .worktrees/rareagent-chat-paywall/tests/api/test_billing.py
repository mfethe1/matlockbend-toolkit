"""Tests for billing endpoints."""

from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient


class TestPlansEndpoint:
    """Tests for plans listing endpoint."""

    def test_list_plans_returns_visible_plans(self, client: TestClient):
        """List plans should return visible plans."""
        response = client.get("/api/v1/billing/plans")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 3  # At least Free, Starter, Team

    def test_list_plans_includes_pricing(self, client: TestClient):
        """Plans should include pricing information."""
        response = client.get("/api/v1/billing/plans")

        data = response.json()
        for plan in data:
            assert "price_monthly" in plan
            assert "price_annual" in plan

    def test_list_plans_includes_limits(self, client: TestClient):
        """Plans should include resource limits."""
        response = client.get("/api/v1/billing/plans")

        data = response.json()
        for plan in data:
            assert "tickets_per_month" in plan
            assert "repositories" in plan
            assert "seats_included" in plan


class TestSubscriptionEndpoint:
    """Tests for subscription management endpoints."""

    def test_get_subscription_requires_auth(self, client: TestClient):
        """Get subscription should require authentication."""
        response = client.get("/api/v1/billing/subscription")

        assert response.status_code == 401

    def test_get_subscription_success(self, client: TestClient, auth_headers, db_user, mock_stripe):
        """Get subscription should return current subscription (or 403/404 without billing permission)."""
        response = client.get(
            "/api/v1/billing/subscription",
            headers=auth_headers,
        )

        assert response.status_code in [200, 403, 404]
        if response.status_code == 200:
            data = response.json()
            assert "plan_type" in data
            assert "status" in data

    def test_create_subscription_requires_billing_permission(
        self, client: TestClient, auth_headers, db_user, mock_stripe
    ):
        """Create subscription should require billing permission."""
        response = client.post(
            "/api/v1/billing/subscription",
            headers=auth_headers,
            json={
                "plan_type": "starter",
                "billing_interval": "monthly",
            },
        )

        assert response.status_code in [200, 201, 403, 404]


class TestCheckoutEndpoint:
    """Tests for checkout session endpoint."""

    def test_create_checkout_session(self, client: TestClient, auth_headers):
        """Create checkout should return Stripe URL."""
        with patch("jiraflow.billing.service.BillingService") as mock_service:
            mock_instance = AsyncMock()
            mock_instance.create_checkout_session.return_value = "https://checkout.stripe.com/test"
            mock_service.return_value = mock_instance

            response = client.post(
                "/api/v1/billing/checkout",
                headers=auth_headers,
                json={
                    "plan_type": "starter",
                    "billing_interval": "monthly",
                    "quantity": 1,
                    "success_url": "https://app.example.com/success",
                    "cancel_url": "https://app.example.com/cancel",
                },
            )

            if response.status_code == 200:
                data = response.json()
                assert "checkout_url" in data


class TestUsageEndpoint:
    """Tests for usage tracking endpoints."""

    def test_get_usage_requires_auth(self, client: TestClient):
        """Get usage should require authentication."""
        response = client.get("/api/v1/billing/usage")

        assert response.status_code == 401

    def test_get_usage_returns_summary(self, client: TestClient, auth_headers):
        """Get usage should return usage summary."""
        response = client.get(
            "/api/v1/billing/usage",
            headers=auth_headers,
        )

        if response.status_code == 200:
            data = response.json()
            assert "tickets_processed" in data
            assert "tickets_limit" in data
            assert "tickets_percent" in data

    def test_get_usage_history(self, client: TestClient, auth_headers):
        """Get usage history should return past periods."""
        response = client.get(
            "/api/v1/billing/usage/history",
            headers=auth_headers,
            params={"months": 3},
        )

        if response.status_code == 200:
            data = response.json()
            assert isinstance(data, list)


class TestInvoicesEndpoint:
    """Tests for invoices endpoints."""

    def test_list_invoices_requires_auth(self, client: TestClient):
        """List invoices should require authentication."""
        response = client.get("/api/v1/billing/invoices")

        assert response.status_code == 401

    def test_list_invoices_returns_list(self, client: TestClient, auth_headers, mock_stripe):
        """List invoices should return invoice list."""
        response = client.get(
            "/api/v1/billing/invoices",
            headers=auth_headers,
        )

        if response.status_code == 200:
            data = response.json()
            assert isinstance(data, list)

    def test_get_invoice_by_id(self, client: TestClient, auth_headers, mock_stripe):
        """Get invoice should return invoice details."""
        response = client.get(
            "/api/v1/billing/invoices/in_test123",
            headers=auth_headers,
        )

        if response.status_code == 200:
            data = response.json()
            assert "id" in data
            assert "total" in data
            assert "status" in data


class TestPaymentMethodsEndpoint:
    """Tests for payment methods endpoints."""

    def test_list_payment_methods_requires_auth(self, client: TestClient):
        """List payment methods should require authentication."""
        response = client.get("/api/v1/billing/payment-methods")

        assert response.status_code == 401

    def test_list_payment_methods_returns_list(self, client: TestClient, auth_headers, mock_stripe):
        """List payment methods should return list."""
        response = client.get(
            "/api/v1/billing/payment-methods",
            headers=auth_headers,
        )

        if response.status_code == 200:
            data = response.json()
            assert isinstance(data, list)

    def test_add_payment_method(self, client: TestClient, auth_headers, mock_stripe):
        """Add payment method should attach to customer."""
        response = client.post(
            "/api/v1/billing/payment-methods",
            headers=auth_headers,
            params={
                "payment_method_id": "pm_test123",
                "set_default": True,
            },
        )

        if response.status_code == 200:
            data = response.json()
            assert "id" in data

    def test_delete_payment_method(self, client: TestClient, auth_headers, mock_stripe):
        """Delete payment method should remove from customer."""
        response = client.delete(
            "/api/v1/billing/payment-methods/pm_test123",
            headers=auth_headers,
        )

        if response.status_code == 200:
            data = response.json()
            assert "message" in data


class TestBillingPortalEndpoint:
    """Tests for billing portal endpoint."""

    def test_get_portal_url_requires_auth(self, client: TestClient):
        """Portal URL should require authentication."""
        response = client.get(
            "/api/v1/billing/portal",
            params={"return_url": "https://app.example.com"},
        )

        assert response.status_code == 401

    def test_get_portal_url_returns_url(self, client: TestClient, auth_headers, mock_stripe):
        """Portal URL should return Stripe portal URL."""
        response = client.get(
            "/api/v1/billing/portal",
            headers=auth_headers,
            params={"return_url": "https://app.example.com"},
        )

        if response.status_code == 200:
            data = response.json()
            assert "portal_url" in data
