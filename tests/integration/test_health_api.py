from fastapi.testclient import TestClient

from medsupply_guardian.core.config import Settings
from medsupply_guardian.main import create_app


def create_test_client() -> TestClient:
    settings = Settings(
        environment="test",
        service_name="medsupply-guardian-test-api",
    )
    return TestClient(create_app(settings=settings))


def test_liveness_returns_service_metadata() -> None:
    with create_test_client() as client:
        response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "medsupply-guardian-test-api",
        "version": "0.1.0",
        "environment": "test",
    }


def test_readiness_is_ready_during_application_lifespan() -> None:
    with create_test_client() as client:
        response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "medsupply-guardian-test-api",
        "version": "0.1.0",
        "environment": "test",
        "dependencies": {"application": "ready"},
    }


def test_openapi_is_available_outside_production() -> None:
    with create_test_client() as client:
        response = client.get("/openapi.json")

    assert response.status_code == 200


def test_readiness_returns_503_when_application_is_not_ready() -> None:
    settings = Settings(environment="test")
    app = create_app(settings=settings)

    with TestClient(app) as client:
        app.state.is_ready = False
        response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"
    assert response.json()["dependencies"]["application"] == "not_configured"
