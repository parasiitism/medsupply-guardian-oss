from datetime import date
from medsupply_guardian.services.expiry import classify_expiry
from medsupply_guardian.schemas.medicine import MedicineBatchCreate
from medsupply_guardian.services.expiry import get_batch_expiry_status

def test_batch_is_expired_before_today() -> None:
    assert classify_expiry(date(2027, 5, 31), date(2027, 6, 1)) == "expired"


def test_batch_expiring_today_is_expiring_soon() -> None:
    assert classify_expiry(date(2027, 6, 1), date(2027, 6, 1)) == "expiring_soon"


def test_batch_at_30_day_boundary_is_expiring_soon() -> None:
    assert classify_expiry(date(2027, 7, 1), date(2027, 6, 1)) == "expiring_soon"


def test_batch_beyond_30_days_is_valid() -> None:
    assert classify_expiry(date(2027, 7, 2), date(2027, 6, 1)) == "valid"

def test_get_batch_expiry_status_uses_batch_date()->None:
    batch=MedicineBatchCreate(
        item_code="SYN-MED-001",
        batch_number="BATCH-A",
        quantity=20,
        expiry_date=date(2027,6,15),
    )

    status=get_batch_expiry_status(batch=batch,today=date(2027,6,1))
    assert status=="expiring_soon"  
