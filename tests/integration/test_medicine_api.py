from datetime import date, timedelta

from fastapi.testclient import TestClient

from medsupply_guardian.core.config import Settings
from medsupply_guardian.main import create_app

from pydantic import SecretStr
from sqlalchemy import create_engine,text
from sqlalchemy.pool import StaticPool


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

def test_get_medicine_batches_returns_batches_for_item(monkeypatch) -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    with engine.begin() as connection:
        connection.execute(
            text(
                """
                CREATE TABLE medicine_batches (
                    id INTEGER PRIMARY KEY,
                    inventory_id INTEGER NOT NULL,
                    batch_number TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    expiry_date TEXT NOT NULL
                )
                """
            )
        )
        connection.execute(
            text(
                """
                INSERT INTO medicine_batches
                    (id, inventory_id, batch_number, quantity, expiry_date)
                VALUES
                    (1, 4, 'BATCH-LATER', 15, '2028-01-31'),
                    (2, 4, 'BATCH-SOONER', 20, '2027-06-30'),
                    (3, 5, 'OTHER-ITEM', 10, '2027-01-01')
                """
            )
        )

    monkeypatch.setattr(
        "medsupply_guardian.main.create_source_engine",
        lambda _settings: engine,
    )

    settings = Settings(
        environment="test",
        source_database_url=SecretStr("sqlite://"),
    )
    app = create_app(settings=settings)

    with TestClient(app) as client:
        response = client.get("/api/v1/inventory/4/batches")
        empty_response = client.get("/api/v1/inventory/999/batches")
        invalid_response = client.get("/api/v1/inventory/0/batches")

    assert response.status_code == 200
    assert [batch["batch_number"] for batch in response.json()] == [
        "BATCH-SOONER",
        "BATCH-LATER",
    ]
    assert empty_response.status_code == 200
    assert empty_response.json() == []
    assert invalid_response.status_code == 422