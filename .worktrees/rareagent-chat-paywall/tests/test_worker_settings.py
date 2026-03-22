import pytest


def test_health_check_ttl_seconds_default():
    from jiraflow.worker.settings import WorkerSettings

    assert WorkerSettings.health_check_ttl_seconds() == 30 * 10


def test_health_check_ttl_seconds_has_minimum(monkeypatch):
    from jiraflow.worker.settings import WorkerSettings

    # If someone misconfigures interval/factor to 0/None, we still enforce >= 30s.
    monkeypatch.setattr(WorkerSettings, "health_check_interval", 1, raising=False)
    monkeypatch.setattr(WorkerSettings, "health_check_ttl_factor", 1, raising=False)

    assert WorkerSettings.health_check_ttl_seconds() == 30


def test_health_check_keys_env_scoped_first(monkeypatch):
    from jiraflow.core import config as config_module
    from jiraflow.worker.settings import WorkerSettings

    monkeypatch.setattr(config_module.settings, "environment", "staging", raising=False)

    keys = WorkerSettings.health_check_keys()

    assert keys[0] == "jiraflow:staging:worker:health"
    assert WorkerSettings.health_check_key in keys
