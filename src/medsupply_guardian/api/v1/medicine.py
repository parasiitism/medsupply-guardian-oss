from datetime import date

from fastapi import APIRouter,HTTPException,Path,Request

from medsupply_guardian.schemas.medicine import MedicineBatchCreate
from medsupply_guardian.services.expiry import (
    ExpiryStatus,
    get_batch_expiry_status,
)
from medsupply_guardian.repositories.medicine import list_medicine_batches
from medsupply_guardian.schemas.medicine import MedicineBatchRecord

router = APIRouter()


@router.post("/medicine-batches/expiry-preview")
def preview_batch_expiry(batch: MedicineBatchCreate) -> dict[str, ExpiryStatus]:
    """Classify a batch using the server's current date."""

    status = get_batch_expiry_status(batch, today=date.today())
    return {"expiry_status": status}

@router.get(
    "/inventory/{inventory_id}/batches",
    response_model=list[MedicineBatchRecord]
)
def get_medicine_batches(
    request:Request,
    inventory_id:int=Path(gt=0),
)->list[MedicineBatchRecord]:
    """
    Return batches for an inventory item,earliest expiry first.
    """
    engine=getattr(request.app.state,"source_engine",None)

    if engine is None:
        raise HTTPException(
            status_code=503,
            detail="Source database is not configured."
        )

    return list_medicine_batches(engine,inventory_id=inventory_id)