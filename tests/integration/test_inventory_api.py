from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine, text
from sqlalchemy.pool import StaticPool

from medsupply_guardian.core.config import Settings
from medsupply_guardian.main import create_app


def test_inventory_api_returns_database_records(monkeypatch) -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    with engine.begin() as connection:
        connection.execute(
            text(
                """
                CREATE TABLE inventory (
                    id INTEGER PRIMARY KEY,
                    item_code TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
        )
        connection.execute(
            text(
                """
                INSERT INTO inventory (id, item_code, quantity, updated_at)
                VALUES (1, 'SYN-GLOVE-001', 240, '2026-01-01T08:00:00+00:00')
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
        response = client.get("/api/v1/inventory")
        item_response=client.get("/api/v1/inventory/1")
        missing_response=client.get("/api/v1/inventory/999")

    assert response.status_code == 200

    records = response.json()
    assert len(records) == 1
    assert records[0]["id"] == 1
    assert records[0]["item_code"] == "SYN-GLOVE-001"
    assert records[0]["quantity"] == 240

    assert item_response.status_code==200
    assert item_response.json()["item_code"]=="SYN-GLOVE-001"
    assert missing_response.status_code==404
    assert missing_response.json()["error"]["code"] == "INVENTORY_NOT_FOUND"

def test_inventory_api_returns_503_when_database_is_not_configured() -> None:
    settings = Settings(
        environment="test",
        source_database_url=None,
    )
    app = create_app(settings=settings)

    with TestClient(app) as client:
        response = client.get("/api/v1/inventory")

    assert response.status_code == 503
    assert response.json()["detail"] == "Source database is not configured."