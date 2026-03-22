import inspect


def test_worker_settings_exposes_functions_and_cron_jobs():
    """Regression: workers must schedule health_check cron + bind functions."""
    from jiraflow.worker.settings import WorkerSettings

    # ARQ discovers tasks via `functions` and periodic hooks via `cron_jobs`.
    assert hasattr(WorkerSettings, "functions")
    assert isinstance(WorkerSettings.functions, list)
    assert WorkerSettings.functions, "WorkerSettings.functions should not be empty"

    assert hasattr(WorkerSettings, "cron_jobs")
    assert isinstance(WorkerSettings.cron_jobs, list)
    assert WorkerSettings.cron_jobs, "WorkerSettings.cron_jobs should not be empty"

    # Ensure the periodic hook exists and is a 1-arg callable (ctx)
    assert hasattr(WorkerSettings, "health_check")
    sig = inspect.signature(WorkerSettings.health_check)
    assert len(sig.parameters) == 1

    # Ensure at least one cron job is the health check
    cron_fns = [getattr(j, "coroutine", None) or getattr(j, "func", None) for j in WorkerSettings.cron_jobs]
    assert any(fn is WorkerSettings.health_check for fn in cron_fns)


def test_worker_settings_health_check_keys_include_legacy_fallback():
    from jiraflow.worker.settings import WorkerSettings

    keys = WorkerSettings.health_check_keys()
    assert len(keys) == 2
    assert keys[1] == WorkerSettings.health_check_key
    assert keys[1] == "jiraflow:worker:health"
