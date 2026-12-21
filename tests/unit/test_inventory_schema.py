from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from medsupply_guardian.schemas.inventory import InventoryRecord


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