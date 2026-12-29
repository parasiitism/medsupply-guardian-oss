from datetime import date, timedelta

from fastapi.testclient import TestClient

from medsupply_guardian.core.config import Settings
from medsupply_guardian.main import create_app


def test_expiry_preview_returns_expiring_soon() -> None:
    app = create_app(Settings(environment="test", source_database_url=None))

    batch = {
        "item_code": "SYN-MED-001",
        "batch_number": "BATCH-A",
        "quantity": 20,
        "expiry_date": (date.today() + timedelta(days=10)).isoformat(),
    }

    with TestClient(app) as client:
        response = client.post("/api/v1/medicine-batches/expiry-preview", json=batch)

    assert response.status_code == 200
    assert response.json() == {"expiry_status": "expiring_soon"}


def test_expiry_preview_rejects_negative_quantity() -> None:
    app = create_app(Settings(environment="test", source_database_url=None))

    batch = {
        "item_code": "SYN-MED-001",
        "batch_number": "BATCH-A",
        "quantity": -1,
        "expiry_date": date.today().isoformat(),
    }

    with TestClient(app) as client:
        response = client.post("/api/v1/medicine-batches/expiry-preview", json=batch)

    assert response.status_code == 422