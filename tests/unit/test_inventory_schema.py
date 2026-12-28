from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from medsupply_guardian.schemas.inventory import InventoryRecord,InventoryCreate,InventoryQuantityUpdate, InventoryThresholdUpdate


def test_inventory_record_accepts_valid_data() -> None:
    record = InventoryRecord(
        id=1,
        item_code="SYN-GLOVE-001",
        quantity=240,
        updated_at=datetime(2026, 1, 1, 8, 0, tzinfo=UTC),
    )

    assert record.item_code == "SYN-GLOVE-001"
    assert record.quantity == 240


def test_inventory_record_rejects_negative_quantity() -> None:
    with pytest.raises(ValidationError):
        InventoryRecord(
            id=1,
            item_code="SYN-GLOVE-001",
            quantity=-1,
            updated_at=datetime(2026, 1, 1, 8, 0, tzinfo=UTC),
        )

def test_inventory_create_accepts_valid_data() -> None:
    item=InventoryCreate(
        item_code="SYN-GLOVE-001",
        quantity=240,
    )
    assert item.item_code=="SYN-GLOVE-001"
    assert item.quantity==240

@pytest.mark.parametrize(
    ("item_code","quantity"),
    [
        ("",5),
        (" ",5),
        ("SYN-GLOVE-001",-1),
    ],
)
def test_inventory_create_rejects_invalid_data(
    item_code:str,
    quantity:int,
)->None:
    with pytest.raises(ValidationError):
        InventoryCreate(
            item_code=item_code,
            quantity=quantity,
        )

def test_quantity_update_accepts_positive_quantity() -> None:
    update=InventoryQuantityUpdate(quantity=35)
    assert update.quantity==35


def test_quantity_update_accepts_zero() -> None:
    update=InventoryQuantityUpdate(quantity=0)

    assert update.quantity==0

def test_quantity_update_rejects_negative_quantity() -> None:
    with pytest.raises(ValidationError):
        InventoryQuantityUpdate(quantity=-1)

def test_threshold_update_accepts_positive_value() -> None:
    update = InventoryThresholdUpdate(low_stock_threshold=20)

    assert update.low_stock_threshold == 20


def test_threshold_update_accepts_zero() -> None:
    update = InventoryThresholdUpdate(low_stock_threshold=0)

    assert update.low_stock_threshold == 0


def test_threshold_update_rejects_negative_value() -> None:
    with pytest.raises(ValidationError):
        InventoryThresholdUpdate(low_stock_threshold=-1)