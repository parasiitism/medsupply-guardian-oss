from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from medsupply_guardian.schemas.inventory import InventoryCreate,InventoryQuantityUpdate
from medsupply_guardian.repositories.inventory import (
            list_inventory,
            get_inventory_by_id,
            create_inventory_record,
            update_inventory_quantity,
            list_low_stock_inventory,
            update_inventory_threshold,
) 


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

def test_create_inventory_record_saves_and_returns_item(engine: Engine) -> None:
    item = InventoryCreate(
        item_code="SYN-BANDAGE-001",
        quantity=50,
    )

    created = create_inventory_record(engine, item)

    assert created.id is not None
    assert created.item_code == "SYN-BANDAGE-001"
    assert created.quantity == 50

    saved = get_inventory_by_id(engine, created.id)

    assert saved is not None
    assert saved.item_code == "SYN-BANDAGE-001"
    assert saved.quantity == 50

def test_update_inventory_quantity_saves_new_quantity(engine: Engine) -> None:
    created = create_inventory_record(
        engine,
        InventoryCreate(item_code="SYN-BANDAGE-001", quantity=50),
    )

    updated = update_inventory_quantity(
        engine,
        item_id=created.id,
        update=InventoryQuantityUpdate(quantity=35),
    )

    assert updated is not None
    assert updated.id == created.id
    assert updated.quantity == 35

    saved = get_inventory_by_id(engine, created.id)

    assert saved is not None
    assert saved.quantity == 35


def test_update_inventory_quantity_returns_none_when_missing(engine: Engine) -> None:
    updated = update_inventory_quantity(
        engine,
        item_id=999,
        update=InventoryQuantityUpdate(quantity=35),
    )

    assert updated is None

def test_list_low_stock_inventory_filters_and_orders_items(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE inventory ADD COLUMN low_stock_threshold INTEGER NOT NULL DEFAULT 50"))
        connection.execute(
            text(
                """
                INSERT INTO inventory (id, item_code, quantity, updated_at)
                VALUES
                    (1, 'SYN-GLOVE-001', 50, '2026-01-01T08:00:00+00:00'),
                    (2, 'SYN-MASK-001', 75, '2026-01-01T08:00:00+00:00'),
                    (3, 'SYN-BANDAGE-001', 10, '2026-01-01T08:00:00+00:00')
                """
            )
        )

    records = list_low_stock_inventory(engine, threshold=50)

    assert [record.item_code for record in records] == [
        "SYN-BANDAGE-001",
        "SYN-GLOVE-001",
    ]
    assert [record.quantity for record in records] == [10, 50]


def test_low_stock_uses_each_items_saved_threshold(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE inventory ADD COLUMN low_stock_threshold INTEGER NOT NULL DEFAULT 50"))
        connection.execute(text("""
            INSERT INTO inventory (id, item_code, quantity, updated_at, low_stock_threshold)
            VALUES (1, 'SYN-A', 30, '2026-01-01T08:00:00+00:00', 20),
                   (2, 'SYN-B', 30, '2026-01-01T08:00:00+00:00', 30)
        """))
    assert [item.item_code for item in list_low_stock_inventory(engine)] == ['SYN-B']
    assert update_inventory_threshold(engine, item_id=1, threshold=30) == 30
    assert [item.item_code for item in list_low_stock_inventory(engine)] == ['SYN-A', 'SYN-B']


def test_update_inventory_threshold_saves_value(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                "ALTER TABLE inventory "
                "ADD COLUMN low_stock_threshold INTEGER NOT NULL DEFAULT 50"
            )
        )
        connection.execute(
            text(
                """
                INSERT INTO inventory (id, item_code, quantity, updated_at)
                VALUES (1, 'SYN-GLOVE-001', 35, '2026-01-01T08:00:00+00:00')
                """
            )
        )

    result = update_inventory_threshold(engine, item_id=1, threshold=20)

    assert result == 20

    with engine.connect() as connection:
        saved = connection.execute(
            text("SELECT low_stock_threshold FROM inventory WHERE id = 1")
        ).scalar_one()

    assert saved == 20


def test_update_inventory_threshold_returns_none_for_missing_item(
    engine: Engine,
) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                "ALTER TABLE inventory "
                "ADD COLUMN low_stock_threshold INTEGER NOT NULL DEFAULT 50"
            )
        )

    result = update_inventory_threshold(engine, item_id=999, threshold=20)

    assert result is None
