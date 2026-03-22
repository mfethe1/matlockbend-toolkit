from datetime import UTC

from jiraflow.maintenance.discovery import ServiceRegistry, ServiceStatus


def test_worker_heartbeat_sets_tz_aware_datetime_and_promotes_starting_to_healthy():
    registry = ServiceRegistry()

    instance = registry.register(service_name="worker", host="127.0.0.1", port=9999)
    assert instance.status == ServiceStatus.STARTING
    assert instance.last_heartbeat.tzinfo is UTC

    ok = registry.heartbeat(instance.id)
    assert ok is True

    instance2 = registry.get_instance(instance.id)
    assert instance2 is not None
    assert instance2.last_heartbeat.tzinfo is UTC
    assert instance2.status == ServiceStatus.HEALTHY


def test_heartbeat_returns_false_for_unknown_instance():
    registry = ServiceRegistry()
    assert registry.heartbeat("missing") is False
