from unittest.mock import Mock
from datetime import UTC,datetime
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage
from pydantic import SecretStr
from sqlalchemy import create_engine, text
from sqlalchemy.pool import StaticPool

from medsupply_guardian.core.config import Settings
from medsupply_guardian.main import create_app
from medsupply_guardian.schemas.inventory import InventoryRecord

def test_stock_analysis_reads_inventory_and_returns_result(monkeypatch) -> None:
    # Create a temporary database for this test.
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
                VALUES (1, 'SYN-GLOVE-001', 35, '2026-01-01T08:00:00+00:00')
                """
            )
        )

    # Tell the app to use the temporary database.
    monkeypatch.setattr(
        "medsupply_guardian.main.create_source_engine",
        lambda _settings: engine,
    )

    # Replace the real Ollama model with a predictable response.
    fake_model = Mock()
    fake_model.invoke.return_value = AIMessage(
        content="The item is below the stock threshold."
    )
    monkeypatch.setattr(
        "medsupply_guardian.agents.ai_stock_workflow.ChatOllama",
        lambda **kwargs: fake_model,
    )

    settings = Settings(
        environment="test",
        source_database_url=SecretStr("sqlite://"),
    )
    app = create_app(settings=settings)

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/inventory/1/stock-analysis",
            params={"threshold": 50},
        )

    assert response.status_code == 200
    assert response.json() == {
        "item_id": 1,
        "item_code": "SYN-GLOVE-001",
        "quantity": 35,
        "threshold": 50,
        "status": "low_stock",
        "explanation": "The item is below the stock threshold.",
    }
    fake_model.invoke.assert_called_once()

def test_stock_analysis_returns_404_for_missing_item(monkeypatch) -> None:
    # Create an empty inventory table.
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

    monkeypatch.setattr(
        "medsupply_guardian.main.create_source_engine",
        lambda _settings: engine,
    )

    fake_model_class = Mock()
    monkeypatch.setattr(
        "medsupply_guardian.agents.ai_stock_workflow.ChatOllama",
        fake_model_class,
    )

    settings = Settings(
        environment="test",
        source_database_url=SecretStr("sqlite://"),
    )
    app = create_app(settings=settings)

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/inventory/999/stock-analysis",
            params={"threshold": 50},
        )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "INVENTORY_NOT_FOUND"
    fake_model_class.assert_not_called()


def test_stock_analysis_rejects_negative_threshold(monkeypatch) -> None:
    # We only need an engine here: FastAPI should reject the request
    # before it reads from the database.
    engine = create_engine("sqlite://")

    monkeypatch.setattr(
        "medsupply_guardian.main.create_source_engine",
        lambda _settings: engine,
    )

    fake_model_class = Mock()
    monkeypatch.setattr(
        "medsupply_guardian.agents.ai_stock_workflow.ChatOllama",
        fake_model_class,
    )

    settings = Settings(
        environment="test",
        source_database_url=SecretStr("sqlite://"),
    )
    app = create_app(settings=settings)

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/inventory/1/stock-analysis",
            params={"threshold": -1},
        )

    assert response.status_code == 422
    fake_model_class.assert_not_called()

def test_stock_analysis_returns_503_when_ai_is_unavailable(monkeypatch) -> None:
    engine = create_engine("sqlite://")

    monkeypatch.setattr(
        "medsupply_guardian.main.create_source_engine",
        lambda _settings: engine,
    )

    # Give the endpoint a sample item without querying a real database.
    item = InventoryRecord(
        id=1,
        item_code="SYN-GLOVE-001",
        quantity=35,
        updated_at=datetime.now(UTC),
    )
    monkeypatch.setattr(
        "medsupply_guardian.api.v1.inventory.get_inventory_by_id",
        lambda _engine, item_id: item,
    )

    # Simulate Ollama being unavailable.
    fake_model = Mock()
    fake_model.invoke.side_effect = ConnectionError("Ollama is unavailable")
    monkeypatch.setattr(
        "medsupply_guardian.agents.ai_stock_workflow.ChatOllama",
        lambda **kwargs: fake_model,
    )

    settings = Settings(
        environment="test",
        source_database_url=SecretStr("sqlite://"),
    )
    app = create_app(settings=settings)

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/inventory/1/stock-analysis",
            params={"threshold": 50},
        )

    assert response.status_code == 503
    assert response.json()["detail"] == "The local AI service is unavailable."
    fake_model.invoke.assert_called_once()