from jiraflow.api.routes.memu import _build_metadata_where


def test_build_metadata_where_empty():
    params = {"query": "foo", "k": 5}
    where = _build_metadata_where(None, params)
    assert where == ""
    assert params == {"query": "foo", "k": 5}


def test_build_metadata_where_with_tags_agent_source():
    params = {"query": "foo", "k": 5}
    where = _build_metadata_where(
        {"agent": "winnie", "source": "cron", "tags": ["ux", "memu"]}, params
    )

    assert "metadata->>'agent' = :agent" in where
    assert "metadata->>'source' = :source" in where
    assert "jsonb_array_elements_text" in where
    assert ":tag_0" in where and ":tag_1" in where
    assert params["agent"] == "winnie"
    assert params["source"] == "cron"
    assert params["tag_0"] == "ux"
    assert params["tag_1"] == "memu"
