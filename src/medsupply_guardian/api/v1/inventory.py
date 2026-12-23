from fastapi import APIRouter, HTTPException, Request

from medsupply_guardian.core.exceptions import InventoryNotFoundError
from medsupply_guardian.repositories.inventory import (
    create_inventory_record,
    get_inventory_by_id,
    list_inventory,
    update_inventory_quantity,
)
from medsupply_guardian.schemas.inventory import (
    InventoryCreate,
    InventoryRecord,
    InventoryQuantityUpdate,
)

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


@router.post("/inventory", response_model=InventoryRecord, status_code=201)
def create_inventory_item(item: InventoryCreate, request: Request) -> InventoryRecord:
    """Create one inventory record."""
    engine = getattr(request.app.state, "source_engine", None)

    if engine is None:
        raise HTTPException(status_code=503, detail="Source database is not configured.")

    return create_inventory_record(engine, item)

@router.patch("/inventory/{item_id}",response_model=InventoryRecord)
def update_inventory_item(
    item_id:int,
    update:InventoryQuantityUpdate,
    request:Request,
)->InventoryRecord:
    """
    Replace the quantity of one inventory item.
    """
    engine=getattr(request.app.state,"source_engine",None)

    if engine is None:
        raise HTTPException(
            status_code=503,
            detail="Source database is not configured",
        )

    record=update_inventory_quantity(engine=engine,item_id=item_id,update=update)

    if record is None:
        raise InventoryNotFoundError()

    return record