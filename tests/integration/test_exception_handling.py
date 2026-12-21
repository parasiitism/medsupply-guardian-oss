from fastapi.testclient import TestClient

from medsupply_guardian.core.config import Settings
from medsupply_guardian.core.exceptions import InventoryNotFoundError
from medsupply_guardian.main import create_app


def test_inventory_not_found_returns_consistent_error() -> None:
    app = create_app(Settings(environment="test"))

    @app.get("/test/inventory-error")
    async def trigger_error() -> None:
        raise InventoryNotFoundError()

    with TestClient(app) as client:
        response = client.get("/test/inventory-error")

    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "INVENTORY_NOT_FOUND",
            "message": "The requested inventory item was not found.",
        }
    }