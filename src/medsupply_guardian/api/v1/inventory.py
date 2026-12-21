from fastapi import APIRouter, HTTPException, Request

from medsupply_guardian.repositories.inventory import list_inventory
from medsupply_guardian.schemas.inventory import InventoryRecord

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