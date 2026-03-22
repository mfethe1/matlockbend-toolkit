import pytest
from fastapi import FastAPI


@pytest.mark.asyncio
async def test_production_requires_webhook_secrets(monkeypatch):
    """In production, we should fail fast if webhook secrets are missing."""

    from jiraflow.api import app as app_module
    from jiraflow.core.config import Settings

    test_settings = Settings(
        environment="production",
        allow_insecure_webhooks=False,
        auth={"jwt_secret_key": "x" * 32},
        github={"webhook_secret": None},
        jira={"webhook_secret": None},
    )

    monkeypatch.setattr(app_module, "settings", test_settings)

    with pytest.raises(RuntimeError, match="requires webhook secrets"):
        async with app_module.lifespan(FastAPI()):
            pass


@pytest.mark.asyncio
async def test_production_can_override_missing_webhook_secrets(monkeypatch):
    """We allow an explicit override for one-off debugging."""

    from jiraflow.api import app as app_module
    from jiraflow.core.config import Settings

    test_settings = Settings(
        environment="production",
        allow_insecure_webhooks=True,
        auth={"jwt_secret_key": "x" * 32},
        github={"webhook_secret": None},
        jira={"webhook_secret": None},
    )

    monkeypatch.setattr(app_module, "settings", test_settings)

    # Should not raise from webhook validation (other init may fail; we just check we get past
    # the validation block by stopping immediately).
    ctx = app_module.lifespan(FastAPI())
    await ctx.__aenter__()
    await ctx.__aexit__(None, None, None)
