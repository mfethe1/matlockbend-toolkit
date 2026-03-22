def test_worker_settings_exports_functions_and_cron_jobs() -> None:
    """Regression test: worker must schedule periodic health_check.

    We previously had production incidents where the worker would start but stop
    emitting Redis heartbeats because `cron_jobs` wasn’t wired up.

    This test is intentionally minimal (no reload / monkeypatching) to avoid
    flakiness: we just assert the module-level bindings exist.
    """

    from jiraflow.worker.settings import WorkerSettings

    assert hasattr(WorkerSettings, "functions"), "WorkerSettings.functions must be bound at import time"
    assert WorkerSettings.functions, "WorkerSettings.functions should not be empty"

    assert hasattr(WorkerSettings, "cron_jobs"), "WorkerSettings.cron_jobs must be bound at import time"
    assert WorkerSettings.cron_jobs, "WorkerSettings.cron_jobs should include health_check"

    # Ensure at least one cron job invokes the health_check callable.
    assert any(
        getattr(job, "coroutine", None) == WorkerSettings.health_check
        for job in WorkerSettings.cron_jobs
    ), "Expected at least one cron job to run WorkerSettings.health_check"
