from sqlalchemy import text
from sqlalchemy.engine import Engine

from medsupply_guardian.schemas.medicine import MedicineBatchRecord

def list_medicine_batches(
        engine:Engine,
        inventory_id:int,
)->list[MedicineBatchRecord]:
    """
    Read batches for one inventory item, earliest expiry first.
    """
    query = text(
        """
        SELECT id, inventory_id, batch_number, quantity, expiry_date
        FROM medicine_batches
        WHERE inventory_id = :inventory_id
        ORDER BY expiry_date, id
        LIMIT 100
        """
    )

    with engine.connect() as connection:
        result=connection.execute(query,{"inventory_id":inventory_id})
        rows=result.mappings().all()

        return [MedicineBatchRecord.model_validate(row) for row in rows]

    
def compare_inventory_and_batch_quantities(
    engine: Engine,
    inventory_id: int,
) -> dict[str, int] | None:
    """Compare an item's inventory quantity with the sum of its batches."""

    query = text(
        """
        SELECT
            inventory.quantity AS inventory_quantity,
            COALESCE(SUM(medicine_batches.quantity), 0) AS batch_quantity
        FROM inventory
        LEFT JOIN medicine_batches
            ON medicine_batches.inventory_id = inventory.id
        WHERE inventory.id = :inventory_id
        GROUP BY inventory.id, inventory.quantity
        """
    )

    with engine.connect() as connection:
        row = connection.execute(
            query,
            {"inventory_id": inventory_id},
        ).mappings().first()

    if row is None:
        return None

    return {
        "inventory_quantity": row["inventory_quantity"],
        "batch_quantity": row["batch_quantity"],
    }