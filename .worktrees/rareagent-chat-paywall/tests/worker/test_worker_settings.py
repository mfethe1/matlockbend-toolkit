import pytest


def test_health_check_ttl_seconds_has_safe_minimum(monkeypatch):
    """TTL should be comfortably above interval and never below 30s."""
    from jiraflow.worker.settings import WorkerSettings

    # Snapshot + restore so we don't leak state across tests.
    orig_interval = WorkerSettings.health_check_interval
    orig_factor = WorkerSettings.health_check_ttl_factor

    try:
        WorkerSettings.health_check_interval = 5
        WorkerSettings.health_check_ttl_factor = 2
        assert WorkerSettings.health_check_ttl_seconds() == 30

        WorkerSettings.health_check_interval = 30
        WorkerSettings.health_check_ttl_factor = 4
        assert WorkerSettings.health_check_ttl_seconds() == 120
    finally:
        WorkerSettings.health_check_interval = orig_interval
        WorkerSettings.health_check_ttl_factor = orig_factor


def test_health_check_keys_are_env_scoped(monkeypatch):
    from jiraflow.worker.settings import WorkerSettings

    from jiraflow.core import config as config_module

    monkeypatch.setattr(config_module.settings, "environment", "staging", raising=False)

    keys = WorkerSettings.health_check_keys()
    assert keys[0] == "jiraflow:staging:worker:health"
    assert keys[1] == WorkerSettings.health_check_key


def test_health_check_keys_sanitize_environment_name(monkeypatch):
    """Ensure weird env names can't produce surprising Redis keys."""
    from jiraflow.worker.settings import WorkerSettings

    from jiraflow.core import config as config_module

    monkeypatch.setattr(config_module.settings, "environment", "Production !!! ", raising=False)

    keys = WorkerSettings.health_check_keys()
    assert keys[0] == "jiraflow:production:worker:health"


def test_build_cron_jobs_supports_subminute_intervals():
    """If interval divides 60, we schedule at multiple seconds in the minute."""
    from jiraflow.worker import settings as worker_settings_module
    from jiraflow.worker.settings import WorkerSettings

    orig_interval = WorkerSettings.health_check_interval

    try:
        WorkerSettings.health_check_interval = 15
        cron_jobs = worker_settings_module._build_cron_jobs()

        assert len(cron_jobs) == 1
        job = cron_jobs[0]
        assert job.name == "health_check"
        assert job.second == {0, 15, 30, 45}
    finally:
        WorkerSettings.health_check_interval = orig_interval


def test_build_cron_jobs_falls_back_to_once_per_minute():
    from jiraflow.worker import settings as worker_settings_module
    from jiraflow.worker.settings import WorkerSettings

    orig_interval = WorkerSettings.health_check_interval

    try:
        WorkerSettings.health_check_interval = 70
        cron_jobs = worker_settings_module._build_cron_jobs()

        assert len(cron_jobs) == 1
        job = cron_jobs[0]
        assert job.name == "health_check"
        assert job.second == {0}
    finally:
        WorkerSettings.health_check_interval = orig_interval
