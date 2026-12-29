from datetime import date,timedelta
from medsupply_guardian.schemas.medicine import MedicineBatchCreate
from typing import Literal


ExpiryStatus = Literal["expired", "expiring_soon", "valid"]

def classify_expiry(expiry_date:date,today:date)->ExpiryStatus:
    """
    Classify a batch using an explicity reference date.
    """

    if expiry_date<today:
        return "expired"

    if expiry_date<=today + timedelta(days=30):
        return "expiring_soon"

    return "valid"

def get_batch_expiry_status(
        batch:MedicineBatchCreate,
        today:date,
)->ExpiryStatus:
    """
    Return the expiry status for a medicine batch.
    """
    return classify_expiry(batch.expiry_date,today=today)
