from sqlalchemy import text
from sqlalchemy.engine import Engine

from medsupply_guardian.schemas.inventory import InventoryRecord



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

