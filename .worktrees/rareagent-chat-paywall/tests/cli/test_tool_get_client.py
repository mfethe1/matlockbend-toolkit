import json
from pathlib import Path


def test_get_client_env_overrides_config(monkeypatch, tmp_path):
    # Force config path into temp home.
    from jiraflow.cli import tool as tool_module

    monkeypatch.setattr(tool_module.Path, "home", lambda: tmp_path)

    # Write a config that should be overridden by env vars.
    config_dir = tmp_path / ".jiraflow"
    config_dir.mkdir(parents=True, exist_ok=True)
    (config_dir / "config.json").write_text(
        json.dumps({"api_url": "http://from-config:8000", "api_key": "from-config"})
    )

    monkeypatch.setenv("JIRAFLOW_API_URL", "http://from-env:9000")
    monkeypatch.setenv("JIRAFLOW_API_KEY", "from-env")

    with tool_module.get_client() as client:
        assert str(client.base_url) == "http://from-env:9000"
        assert client.headers.get("Authorization") == "Bearer from-env"


def test_get_client_uses_config_when_env_missing(monkeypatch, tmp_path):
    from jiraflow.cli import tool as tool_module

    monkeypatch.setattr(tool_module.Path, "home", lambda: tmp_path)

    config_dir = tmp_path / ".jiraflow"
    config_dir.mkdir(parents=True, exist_ok=True)
    (config_dir / "config.json").write_text(
        json.dumps({"api_url": "http://from-config:8000", "api_key": "from-config"})
    )

    monkeypatch.delenv("JIRAFLOW_API_URL", raising=False)
    monkeypatch.delenv("JIRAFLOW_API_KEY", raising=False)

    with tool_module.get_client() as client:
        assert str(client.base_url) == "http://from-config:8000"
        assert client.headers.get("Authorization") == "Bearer from-config"
