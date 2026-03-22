import pytest


@pytest.mark.asyncio
async def test_agent_tasks_hot_path_indexes_exist(db_init):
    """Basic safeguard that hot-path columns are indexed in ORM metadata.

    In tests we create tables from SQLAlchemy metadata (not alembic), so this
    ensures model definitions include the intended indexes.
    """

    import sqlalchemy as sa

    from jiraflow.core.database import db

    async with db.engine.begin() as conn:

        def _get_indexes(sync_conn):
            insp = sa.inspect(sync_conn)
            return insp.get_indexes("agent_tasks")

        indexes = await conn.run_sync(_get_indexes)

    names = {idx["name"] for idx in indexes}

    # SQLAlchemy auto-names indexes for index=True mapped_columns; we assert on
    # column coverage rather than exact names.
    cols_by_index = {idx["name"]: tuple(idx["column_names"]) for idx in indexes}

    def has_index_on(col: str) -> bool:
        return any(col in cols for cols in cols_by_index.values())

    assert has_index_on("pr_number"), f"expected an index including pr_number, got: {cols_by_index}"
    assert has_index_on("organization_id"), (
        f"expected an index including organization_id, got: {cols_by_index}"
    )
    assert has_index_on("ticket_id"), f"expected an index including ticket_id, got: {cols_by_index}"
