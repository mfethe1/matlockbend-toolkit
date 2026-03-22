from pydantic import ValidationError

from jiraflow.api.routes.memu import MAX_MEMU_SEARCH_K, MAX_MEMU_TEXT_CHARS, MemUSearchRequest, MemUUpsertRequest


def test_upsert_rejects_empty_content():
    try:
        MemUUpsertRequest(content="   ", metadata={})
        assert False, "Expected ValidationError"
    except ValidationError as exc:
        assert "content cannot be empty" in str(exc)


def test_search_clamps_k_and_limit():
    req = MemUSearchRequest(query="memu status", k=999, limit=999)
    assert req.k == MAX_MEMU_SEARCH_K
    assert req.limit == MAX_MEMU_SEARCH_K


def test_search_rejects_oversized_query():
    too_long = "x" * (MAX_MEMU_TEXT_CHARS + 1)
    try:
        MemUSearchRequest(query=too_long, k=5)
        assert False, "Expected ValidationError"
    except ValidationError as exc:
        assert "query too long" in str(exc)
