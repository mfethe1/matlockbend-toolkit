import pytest


def _get_job_seconds(job):
    return getattr(job, "second", None)


def _normalize_seconds(seconds):
    """Normalize arq's `second` field to a set[int] for easy assertions."""

    if seconds is None:
        return set()
    if isinstance(seconds, int):
        return {seconds}
    # arq may store list[int] or set[int]
    return set(seconds)


def test_build_cron_jobs_uses_second_offsets_when_interval_divides_minute(monkeypatch):
    """If health_check_interval is <=60 and divides evenly into 60, schedule
    multiple seconds per minute.

    This avoids long gaps between heartbeats when the interval is small.
    """

    from jiraflow.worker import settings as worker_settings
    from jiraflow.worker.settings import WorkerSettings

    monkeypatch.setattr(WorkerSettings, "health_check_interval", 15)

    jobs = worker_settings._build_cron_jobs()
    assert len(jobs) == 1

    seconds = _get_job_seconds(jobs[0])
    assert _normalize_seconds(seconds) == {0, 15, 30, 45}
    assert getattr(jobs[0], "run_at_startup", None) is True


def test_build_cron_jobs_falls_back_to_once_per_minute_for_odd_intervals(monkeypatch):
    from jiraflow.worker import settings as worker_settings
    from jiraflow.worker.settings import WorkerSettings

    monkeypatch.setattr(WorkerSettings, "health_check_interval", 61)

    jobs = worker_settings._build_cron_jobs()
    assert len(jobs) == 1
    seconds = _get_job_seconds(jobs[0])
    assert _normalize_seconds(seconds) == {0}


@pytest.mark.parametrize(
    "interval,expected",
    [
        (30, 300),  # default 10x ttl factor
        (5, 50),
        (1, 30),  # min ttl
    ],
)
def test_health_check_ttl_seconds_defaults_are_generous(monkeypatch, interval, expected):
    from jiraflow.worker.settings import WorkerSettings

    monkeypatch.setattr(WorkerSettings, "health_check_interval", interval)
    # Ensure we exercise the default path if the factor attribute is missing.
    monkeypatch.delattr(WorkerSettings, "health_check_ttl_factor", raising=False)

    assert WorkerSettings.health_check_ttl_seconds() == expected
