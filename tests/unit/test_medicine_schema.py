from datetime import date

import pytest
from pydantic import ValidationError

from medsupply_guardian.schemas.medicine import MedicineBatchCreate
from medsupply_guardian.schemas.medicine import MedicineBatchSave

def test_medicine_batch_accepts_valid_data() -> None:
    batch=MedicineBatchCreate(
        item_code="SYN-MED-001",
        batch_number="BATCH-A",
        quantity=20,
        expiry_date=date(2027,6,30),
    )

    assert batch.quantity==20
    assert batch.expiry_date==date(2027,6,30)


def test_medicine_batch_rejects_negative_quantity() -> None:
    with pytest.raises(ValidationError):
        MedicineBatchCreate(
            item_code="SYN-MED-001",
            batch_number="BATCH-A",
            quantity=-1,
            expiry_date=date(2027,6,30),
        )

def test_medicine_batch_rejects_empty_batch_number() -> None:
    with pytest.raises(ValidationError):
        MedicineBatchCreate(
            item_code="SYN-MED-001",
            batch_number=" ",
            quantity=20,
            expiry_date=date(2027, 6, 30),
        )

def test_medicine_batch_save_accepts_valid_data() -> None:
    batch = MedicineBatchSave(
        inventory_id=4,
        batch_number="BATCH-A",
        quantity=20,
        expiry_date=date(2027, 6, 30),
    )

    assert batch.inventory_id == 4
    assert batch.quantity == 20


def test_medicine_batch_save_rejects_invalid_inventory_id() -> None:
    with pytest.raises(ValidationError):
        MedicineBatchSave(
            inventory_id=0,
            batch_number="BATCH-A",
            quantity=20,
            expiry_date=date(2027, 6, 30),
        )