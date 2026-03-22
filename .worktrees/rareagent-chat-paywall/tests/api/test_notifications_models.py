from __future__ import annotations

from uuid import UUID

import pytest
from pydantic import ValidationError

from jiraflow.api.routes.notifications import NotificationPreferences


def test_notification_preferences_quiet_hours_accepts_hhmm() -> None:
    prefs = NotificationPreferences(
        user_id=UUID("00000000-0000-0000-0000-000000000000"),
        quiet_hours_start="22:30",
        quiet_hours_end="07:15",
        timezone="America/Indianapolis",
    )

    assert prefs.quiet_hours_start == "22:30"
    assert prefs.quiet_hours_end == "07:15"


@pytest.mark.parametrize(
    "bad",
    [
        "7:15",  # missing leading zero
        "24:00",  # hour out of range
        "23:60",  # minute out of range
        "aa:bb",  # nonsense
        "",  # empty
    ],
)
def test_notification_preferences_quiet_hours_rejects_invalid(bad: str) -> None:
    with pytest.raises(ValidationError):
        NotificationPreferences(
            user_id=UUID("00000000-0000-0000-0000-000000000000"),
            quiet_hours_start=bad,
        )


def test_notification_preferences_updated_at_is_timezone_aware() -> None:
    prefs = NotificationPreferences(user_id=UUID("00000000-0000-0000-0000-000000000000"))
    assert prefs.updated_at.tzinfo is not None
