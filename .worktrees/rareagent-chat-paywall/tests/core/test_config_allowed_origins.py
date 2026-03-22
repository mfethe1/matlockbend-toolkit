import os

from jiraflow.core.config import Settings


def test_allowed_origins_filters_empty_entries(monkeypatch):
    # Comma-separated env var often includes blanks from templating or trailing commas
    monkeypatch.setenv("ALLOWED_ORIGINS", "http://a.com, ,http://b.com,,")
    s = Settings()
    assert s.allowed_origins == ["http://a.com", "http://b.com"]


def test_allowed_origins_list_filters_empty_entries(monkeypatch):
    # When passed programmatically, it should also filter blanks
    monkeypatch.delenv("ALLOWED_ORIGINS", raising=False)
    s = Settings(allowed_origins=["http://a.com", " ", "", "http://b.com"])  # type: ignore[arg-type]
    assert s.allowed_origins == ["http://a.com", "http://b.com"]
