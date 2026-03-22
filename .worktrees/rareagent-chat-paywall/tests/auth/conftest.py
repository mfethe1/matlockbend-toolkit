"""Auth test configuration - overrides for unit tests."""

import pytest


@pytest.fixture(scope="function", autouse=True)
def db_init():
    """Override parent db_init to skip database for auth unit tests."""
    yield
