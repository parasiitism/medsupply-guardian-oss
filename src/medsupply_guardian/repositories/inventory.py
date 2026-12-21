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