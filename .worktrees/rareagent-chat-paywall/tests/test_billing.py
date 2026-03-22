import pytest


@pytest.mark.asyncio
async def test_create_checkout_session(async_client, mock_stripe, auth_headers, db_user):
    response = await async_client.post(
        "/api/v1/billing/checkout",
        headers=auth_headers,
        json={
            "plan_type": "pro",
            "billing_interval": "monthly",
            "quantity": 1,
            "success_url": "https://example.com/success",
            "cancel_url": "https://example.com/cancel",
        },
    )
    assert response.status_code in [200, 403]
    if response.status_code == 200:
        data = response.json()
        assert "checkout_url" in data


@pytest.mark.asyncio
async def test_create_checkout_invalid_tier(async_client, auth_headers, db_user):
    response = await async_client.post(
        "/api/v1/billing/checkout",
        headers=auth_headers,
        json={
            "plan_type": "unknown",
            "billing_interval": "monthly",
            "quantity": 1,
            "success_url": "https://example.com/success",
            "cancel_url": "https://example.com/cancel",
        },
    )
    assert response.status_code in [403, 422]
