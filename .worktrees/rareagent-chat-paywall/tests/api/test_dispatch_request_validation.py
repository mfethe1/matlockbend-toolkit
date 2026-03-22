from pydantic import ValidationError
import pytest

from jiraflow.api.routes.tickets import DispatchRequest


def test_dispatch_request_rejects_invalid_priority():
    with pytest.raises(ValidationError):
        DispatchRequest(priority="urgent")


def test_dispatch_request_rejects_invalid_task_type():
    with pytest.raises(ValidationError):
        DispatchRequest(task_type="do_magic")


def test_dispatch_request_accepts_known_values():
    req = DispatchRequest(priority="high", task_type="write_tests")
    assert req.priority == "high"
    assert req.task_type == "write_tests"
