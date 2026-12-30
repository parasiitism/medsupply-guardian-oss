from datetime import date

from sqlalchemy import create_engine, text

from medsupply_guardian.repositories.medicine import list_medicine_batches
from medsupply_guardian.repositories.medicine import (
    compare_inventory_and_batch_quantities,
)

def test_list_batches_filters_by_item_and_orders_by_expiry() -> None:
    engine = create_engine("sqlite:///:memory:")

    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    """
                    CREATE TABLE medicine_batches (
                        id INTEGER PRIMARY KEY,
                        inventory_id INTEGER NOT NULL,
                        batch_number TEXT NOT NULL,
                        quantity INTEGER NOT NULL,
                        expiry_date TEXT NOT NULL
                    )
                    """
                )
            )
            connection.execute(
                text(
                    """
                    INSERT INTO medicine_batches
                        (id, inventory_id, batch_number, quantity, expiry_date)
                    VALUES
                        (1, 4, 'BATCH-LATER', 15, '2028-01-31'),
                        (2, 4, 'BATCH-SOONER', 20, '2027-06-30'),
                        (3, 5, 'OTHER-ITEM', 10, '2027-01-01')
                    """
                )
            )

        batches = list_medicine_batches(engine, inventory_id=4)

        assert [batch.batch_number for batch in batches] == [
            "BATCH-SOONER",
            "BATCH-LATER",
        ]
        assert batches[0].expiry_date == date(2027, 6, 30)
        assert list_medicine_batches(engine, inventory_id=999) == []
    finally:
        engine.dispose()

def test_compare_inventory_and_batch_quantities() -> None:
    engine = create_engine("sqlite:///:memory:")

    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    """
                    CREATE TABLE inventory (
                        id INTEGER PRIMARY KEY,
                        quantity INTEGER NOT NULL
                    )
                    """
                )
            )
            connection.execute(
                text(
                    """
                    CREATE TABLE medicine_batches (
                        id INTEGER PRIMARY KEY,
                        inventory_id INTEGER NOT NULL,
                        quantity INTEGER NOT NULL
                    )
                    """
                )
            )
            connection.execute(
                text("INSERT INTO inventory (id, quantity) VALUES (1, 35), (2, 0)")
            )
            connection.execute(
                text(
                    """
                    INSERT INTO medicine_batches (id, inventory_id, quantity)
                    VALUES (1, 1, 20), (2, 1, 10)
                    """
                )
            )

        assert compare_inventory_and_batch_quantities(engine, 1) == {
            "inventory_quantity": 35,
            "batch_quantity": 30,
        }
        assert compare_inventory_and_batch_quantities(engine, 2) == {
            "inventory_quantity": 0,
            "batch_quantity": 0,
        }
        assert compare_inventory_and_batch_quantities(engine, 999) is None
    finally:
        engine.dispose()