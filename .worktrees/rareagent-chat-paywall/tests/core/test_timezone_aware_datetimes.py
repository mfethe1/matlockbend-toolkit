from __future__ import annotations

from datetime import UTC, datetime

from jiraflow.excellence.collaboration import UserPresence
from jiraflow.maintenance.discovery import ServiceInstance


def test_service_instance_datetimes_are_timezone_aware() -> None:
    inst = ServiceInstance(id="i1", service_name="svc", host="localhost", port=1234)

    assert inst.registered_at.tzinfo is not None
    assert inst.last_heartbeat.tzinfo is not None

    # Should not raise (naive/aware subtraction)
    _ = (datetime.now(UTC) - inst.last_heartbeat).total_seconds()


def test_user_presence_datetimes_are_timezone_aware() -> None:
    presence = UserPresence(user_id="u1", username="test")

    assert presence.last_active.tzinfo is not None
    assert presence.last_heartbeat.tzinfo is not None

    _ = (datetime.now(UTC) - presence.last_heartbeat).total_seconds()
