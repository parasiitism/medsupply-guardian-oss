from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from medsupply_guardian.repositories.inventory import list_inventory,get_inventory_by_id


@pytest.fixture
def engine() -> Iterator[Engine]:
    """Create a temporary database for each test."""

    test_engine = create_engine("sqlite:///:memory:")

    with test_engine.begin() as connection:
        connection.execute(
            text(
                """
                CREATE TABLE inventory (
                    id INTEGER PRIMARY KEY,
                    item_code TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
        )

    try:
        yield test_engine
    finally:
        test_engine.dispose()


def test_list_inventory_returns_records(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO inventory (id, item_code, quantity, updated_at)
                VALUES (1, 'SYN-GLOVE-001', 240, '2026-01-01T08:00:00+00:00')
                """
            )
        )

    records = list_inventory(engine)

    assert len(records) == 1
    assert records[0].item_code == "SYN-GLOVE-001"
    assert records[0].quantity == 240


def test_list_inventory_returns_empty_list_when_table_is_empty(engine: Engine) -> None:
    assert list_inventory(engine) == []



def test_get_inventory_by_id_returns_matching_record(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO inventory (id, item_code, quantity, updated_at)
                VALUES (1, 'SYN-GLOVE-001', 240, '2026-01-01T08:00:00+00:00')
                """
            )
        )

    record=get_inventory_by_id(engine=engine,item_id=1)

    assert record is not None
    assert record.item_code=="SYN-GLOVE-001"


def test_get_inventory_by_id_returns_none_when_missing(engine:Engine)->None:
    record=get_inventory_by_id(engine,item_id=999)


    assert record is None