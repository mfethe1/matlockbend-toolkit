import inspect

from jiraflow.worker.settings import WorkerSettings


def test_worker_settings_exposes_arq_health_check_hook() -> None:
    """Regression test: ARQ only runs a periodic hook named `health_check`.

    We intentionally implement the logic in `on_health_check` for clarity, but
    must alias it to `health_check` so production workers emit heartbeats.
    """

    assert hasattr(WorkerSettings, "health_check"), "WorkerSettings must define health_check hook"
    assert callable(WorkerSettings.health_check)

    # The hook should be an alias to the implementation.
    # `@classmethod` descriptors don't always preserve object identity, so compare
    # the underlying function.
    assert getattr(WorkerSettings.health_check, "__func__", None) is getattr(
        WorkerSettings.on_health_check, "__func__", None
    )


def test_worker_heartbeat_key_is_nonempty_string() -> None:
    assert isinstance(WorkerSettings.health_check_key, str)
    assert WorkerSettings.health_check_key.strip() != ""


def test_worker_on_health_check_is_async() -> None:
    assert inspect.iscoroutinefunction(WorkerSettings.on_health_check)


def test_worker_settings_registers_healthcheck_cron_job() -> None:
    """Regression: worker heartbeat must be scheduled, not just defined."""

    cron_jobs = getattr(WorkerSettings, "cron_jobs", None)
    assert isinstance(cron_jobs, list)
    assert cron_jobs, "WorkerSettings.cron_jobs should include the health_check job"

    # Be resilient to arq internals: CronJob typically stores the coroutine under
    # `.coroutine`, but fall back to other likely attribute names.
    job_funcs = []
    for job in cron_jobs:
        for attr in ("coroutine", "func", "callable"):
            fn = getattr(job, attr, None)
            if fn is not None:
                job_funcs.append(fn)
                break

    assert job_funcs, "Unable to introspect cron job callables"

    # Compare underlying function objects to avoid descriptor identity issues.
    target = getattr(WorkerSettings.health_check, "__func__", WorkerSettings.health_check)
    underlying = {getattr(fn, "__func__", fn) for fn in job_funcs}
    assert target in underlying
