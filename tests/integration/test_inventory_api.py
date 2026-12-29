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
                    updated_at TEXT NOT NULL,
                    low_stock_threshold INTEGER NOT NULL DEFAULT 50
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
        created_response = client.post(
            "/api/v1/inventory", json={"item_code": "SYN-BANDAGE-001", "quantity": 50}
        )
        assert created_response.status_code == 201
        saved_response = client.get(f"/api/v1/inventory/{created_response.json()['id']}")
        invalid_response = client.post(
            "/api/v1/inventory", json={"item_code": "SYN-INVALID", "quantity": -1}
        )

        updated_response=client.patch(
            "/api/v1/inventory/1",
            json={"quantity":35},
        )
        read_after_update=client.get("/api/v1/inventory/1")
        low_stock_response=client.get(
            "/api/v1/inventory/low-stock",
            params={"threshold":50},
        )
        invalid_threshold_response=client.get(
            "/api/v1/inventory/low-stock",
            params={"threshold":-1},
        )
        missing_update_response=client.patch(
            "/api/v1/inventory/999",
            json={"quantity":35},
        )

        invalid_update_response=client.patch(
            "/api/v1/inventory/1",
            json={"quantity":-1},
        )
        read_after_invalid_update = client.get("/api/v1/inventory/1")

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
    assert created_response.json()["item_code"] == "SYN-BANDAGE-001"
    assert created_response.json()["quantity"] == 50
    assert saved_response.status_code == 200
    assert saved_response.json()["item_code"] == "SYN-BANDAGE-001"
    assert invalid_response.status_code == 422

    assert updated_response.status_code == 200
    assert updated_response.json()["quantity"] == 35

    assert read_after_update.status_code == 200
    assert read_after_update.json()["quantity"] == 35

    assert missing_update_response.status_code == 404
    assert missing_update_response.json()["error"]["code"] == "INVENTORY_NOT_FOUND"

    assert invalid_update_response.status_code == 422
    assert read_after_invalid_update.json()["quantity"] == 35

    assert low_stock_response.status_code == 200
    assert [item["quantity"] for item in low_stock_response.json()] == [35, 50]
    assert invalid_threshold_response.status_code == 422

def test_inventory_api_returns_503_when_database_is_not_configured() -> None:
    settings = Settings(
        environment="test",
        source_database_url=None,
    )
    app = create_app(settings=settings)

    with TestClient(app) as client:
        response = client.get("/api/v1/inventory")
        create_response = client.post(
            "/api/v1/inventory", json={"item_code": "SYN-BANDAGE-001", "quantity": 50}
        )

    assert response.status_code == 503
    assert response.json()["detail"] == "Source database is not configured."
    assert create_response.status_code == 503


def test_update_item_threshold_api(monkeypatch) -> None:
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
                    updated_at TEXT NOT NULL,
                    low_stock_threshold INTEGER NOT NULL DEFAULT 50
                )
                """
            )
        )
        connection.execute(
            text(
                """
                INSERT INTO inventory (id, item_code, quantity, updated_at)
                VALUES (1, 'SYN-GLOVE-001', 35, '2026-01-01T08:00:00+00:00')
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
        response = client.patch(
            "/api/v1/inventory/1/threshold",
            json={"low_stock_threshold": 20},
        )
        after_update = client.get("/api/v1/inventory/low-stock")
        override = client.get("/api/v1/inventory/low-stock", params={"threshold": 35})
        missing = client.patch(
            "/api/v1/inventory/999/threshold",
            json={"low_stock_threshold": 20},
        )
        invalid = client.patch(
            "/api/v1/inventory/1/threshold",
            json={"low_stock_threshold": -1},
        )

        with engine.connect() as connection:
            saved = connection.execute(
                text("SELECT low_stock_threshold FROM inventory WHERE id = 1")
            ).scalar_one()

    assert response.status_code == 200
    assert response.json() == {"item_id": 1, "low_stock_threshold": 20}
    assert saved == 20
    assert after_update.json() == []
    assert [item["id"] for item in override.json()] == [1]
    assert missing.status_code == 404
    assert invalid.status_code == 422
