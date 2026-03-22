from datetime import UTC, datetime, timedelta

from jiraflow.maintenance.discovery import ServiceRegistry, ServiceStatus


def test_cleanup_once_marks_unhealthy_after_timeout_and_deregisters_after_double_timeout():
    now = datetime(2026, 1, 1, 0, 0, 0, tzinfo=UTC)

    def time_provider() -> datetime:
        return now

    registry = ServiceRegistry(time_provider=time_provider)
    registry.define_service("worker", heartbeat_timeout=10)

    instance = registry.register(service_name="worker", host="127.0.0.1", port=9999)

    # Make it stale beyond timeout but not beyond double-timeout
    registry._instances[instance.id].last_heartbeat = now - timedelta(seconds=11)

    registry.cleanup_once()

    inst = registry.get_instance(instance.id)
    assert inst is not None
    assert inst.status == ServiceStatus.UNHEALTHY

    # Now advance beyond double-timeout; instance should be removed
    now = now + timedelta(seconds=10)  # age becomes 21s
    registry.cleanup_once()

    assert registry.get_instance(instance.id) is None
