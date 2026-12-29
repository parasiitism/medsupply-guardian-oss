from fastapi import APIRouter, HTTPException, Request

from medsupply_guardian.core.exceptions import InventoryNotFoundError
from medsupply_guardian.repositories.inventory import (
    create_inventory_record,
    get_inventory_by_id,
    list_inventory,
    list_low_stock_inventory,
    update_inventory_quantity,
    update_inventory_threshold,
)
from medsupply_guardian.schemas.inventory import (
    InventoryCreate,
    InventoryRecord,
    InventoryQuantityUpdate,
    StockAnalysisResponse,
    InventoryThresholdUpdate,
)

from fastapi import Query
from medsupply_guardian.agents.ai_stock_workflow import ai_stock_workflow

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

@router.get("/inventory/low-stock", response_model=list[InventoryRecord])
def get_low_stock_inventory(
    request:Request,
    threshold: int | None = Query(default=None,ge=0),
)->list[InventoryRecord]:
    """
    Use each item's threshold unless a shared override is supplied.
    """
    engine=getattr(request.app.state,"source_engine",None)

    if engine is None:
        raise HTTPException(
            status_code=503,
            detail="Source database is not configured.",
        )
    return list_low_stock_inventory(engine,threshold=threshold)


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

@router.post("/inventory/{item_id}/stock-analysis",
             response_model=StockAnalysisResponse,
            )
def analyze_inventory_stock(
    item_id: int,
    request: Request,
    threshold: int = Query(default=50, ge=0),
) -> dict:
    """Check an inventory item's stock and generate an explanation."""

    engine = getattr(request.app.state, "source_engine", None)

    if engine is None:
        raise HTTPException(
            status_code=503,
            detail="Source database is not configured.",
        )

    item = get_inventory_by_id(engine, item_id=item_id)

    if item is None:
        raise InventoryNotFoundError()

    try:
        result = ai_stock_workflow.invoke(
                {
                    "quantity": item.quantity,
                    "threshold": threshold,
                }
            )
    except ConnectionError as exc:
        raise HTTPException(
            status_code=503,
            detail="The local AI service is unavailable."
        ) from exc

    return {
        "item_id": item.id,
        "item_code": item.item_code,
        "quantity": item.quantity,
        "threshold": threshold,
        "status": result["status"],
        "explanation": result["message"],
    }


@router.patch("/inventory/{item_id}/threshold")
def update_item_threshold(
    item_id:int,
    update:InventoryThresholdUpdate,
    request:Request,
)->dict:
    """
    Update the low-stock threshold for one inventory item.
    """
    engine=getattr(request.app.state,"source_engine",None)

    if engine is None:
        raise HTTPException(
            status_code=503,
            detail="Source database is not configured."
        )

    saved_threshold=update_inventory_threshold(
        engine=engine,
        item_id=item_id,
        threshold=update.low_stock_threshold,
    )

    if saved_threshold is None:
        raise InventoryNotFoundError()

    return {
        "item_id":item_id,
        "low_stock_threshold":saved_threshold,
    }
