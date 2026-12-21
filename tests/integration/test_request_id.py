from uuid import UUID

from fastapi.testclient import TestClient

from medsupply_guardian.core.config import Settings
from medsupply_guardian.main import create_app


def test_each_request_receives_a_unique_request_id() -> None:
    app = create_app(Settings(environment="test"))

    with TestClient(app) as client:
        first_response = client.get("/health/live")
        second_response = client.get("/health/live")

    first_id = first_response.headers["x-request-id"]
    second_id = second_response.headers["x-request-id"]

    assert first_response.status_code == 200
    assert second_response.status_code == 200
    assert UUID(first_id).version == 4
    assert UUID(second_id).version == 4
    assert first_id != second_id
