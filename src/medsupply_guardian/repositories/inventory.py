from datetime import UTC,datetime
from sqlalchemy import text
from sqlalchemy.engine import Engine

from medsupply_guardian.schemas.inventory import (
    InventoryRecord,
    InventoryCreate,
    InventoryQuantityUpdate,
)


def list_inventory(engine:Engine)->list[InventoryRecord]:
    """
    Read up to 100 inventory records from source database
    """

    query = text(
        """
        SELECT id, item_code, quantity, updated_at
        FROM inventory
        ORDER BY id
        LIMIT 100
        """
    )

    with engine.connect() as connection:
        result=connection.execute(query)
        rows=result.mappings().all()

    return [InventoryRecord.model_validate(row) for row in rows]

def get_inventory_by_id(engine: Engine, item_id: int) -> InventoryRecord | None:
    """
    Read one inventory record by ID.
    """

    query = text(
        """
        SELECT id, item_code, quantity, updated_at
        FROM inventory
        WHERE id = :item_id
        """
    )

    with engine.connect() as connection:
        result=connection.execute(query,{"item_id":item_id})
        row=result.mappings().first()


    if row is None:
        return None 

    return InventoryRecord.model_validate(row)

def create_inventory_record(
        engine:Engine,
        item:InventoryCreate,
)->InventoryRecord:
    """
    Save one inventory record and return it.
    """
    query = text(
        """
        INSERT INTO inventory (item_code, quantity, updated_at)
        VALUES (:item_code, :quantity, :updated_at)
        RETURNING id, item_code, quantity, updated_at
        """
    )

    with engine.begin() as connection:
        result=connection.execute(
            query,
            {
                "item_code":item.item_code,
                "quantity":item.quantity,
                "updated_at":datetime.now(UTC),
            },
        )
        row=result.mappings().one()
        record=InventoryRecord.model_validate(row)

    return record

def update_inventory_quantity(
        engine:Engine,
        item_id:int,
        update:InventoryQuantityUpdate,
)->InventoryRecord | None:
    """
    Update one item's quantity and return updated record
    """

    query = text(
        """
        UPDATE inventory
        SET quantity = :quantity,
            updated_at = :updated_at
        WHERE id = :item_id
        RETURNING id, item_code, quantity, updated_at
        """
    )

    with engine.begin() as connection:
        result=connection.execute(
            query,
            {
                "quantity":update.quantity,
                "updated_at":datetime.now(UTC),
                "item_id":item_id,
            }
        )
        row=result.mappings().first()

        if row is None:
            return None 

        return InventoryRecord.model_validate(row)