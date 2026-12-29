from datetime import date

from fastapi import APIRouter

from medsupply_guardian.schemas.medicine import MedicineBatchCreate
from medsupply_guardian.services.expiry import (
    ExpiryStatus,
    get_batch_expiry_status,
)

router = APIRouter()


@router.post("/medicine-batches/expiry-preview")
def preview_batch_expiry(batch: MedicineBatchCreate) -> dict[str, ExpiryStatus]:
    """Classify a batch using the server's current date."""

    status = get_batch_expiry_status(batch, today=date.today())
    return {"expiry_status": status}