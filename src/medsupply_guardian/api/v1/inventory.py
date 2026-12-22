from fastapi import APIRouter, HTTPException, Request

from medsupply_guardian.repositories.inventory import list_inventory,get_inventory_by_id
from medsupply_guardian.schemas.inventory import InventoryRecord
from medsupply_guardian.core.exceptions import InventoryNotFoundError

router = APIRouter()


@router.get("/inventory", response_model=list[InventoryRecord])
def get_inventory(request: Request) -> list[InventoryRecord]:
    """Return inventory records from the source database."""

    engine = getattr(request.app.state, "source_engine", None)

    if engine is None:
        raise HTTPException(
            status_code=503,
            detail="Source database is not configured.",
        )

    return list_inventory(engine)

@router.get("/inventory/{item_id}",response_model=InventoryRecord)
def get_inventory_item(item_id: int, request: Request) -> InventoryRecord:
    """
    Return one inventory record by ID.
    """
    engine=getattr(request.app.state,"source_engine",None)

    if engine is None:
        raise HTTPException(
            status_code=503,
            detail="Source database is not configured.",
        )

    record=get_inventory_by_id(engine,item_id=item_id)
    if record is None:
        raise InventoryNotFoundError()

    return record
