import importlib

import pytest


@pytest.fixture(autouse=True, scope="module")
def restore_worker_functions():
    """Worker queue tests need unpatched module - reload to restore original functions."""
    import jiraflow.worker.queue as queue_module

    patched_start = queue_module.start_workers
    patched_stop = queue_module.stop_workers

    importlib.reload(queue_module)

    yield

    queue_module.start_workers = patched_start
    queue_module.stop_workers = patched_stop
