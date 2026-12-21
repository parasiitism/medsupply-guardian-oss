from unittest.mock import Mock

from fastapi.testclient import TestClient
from pydantic import SecretStr

from medsupply_guardian.core.config import Settings
from medsupply_guardian.core.database import create_source_engine
from medsupply_guardian.main import create_app


def test_app_creates_and_disposes_source_engine(monkeypatch) -> None:
    settings = Settings(
        environment="test",
        source_database_url=SecretStr("sqlite:///:memory:"),
    )

    engine = create_source_engine(settings)
    dispose_spy = Mock(wraps=engine.dispose)
    monkeypatch.setattr(engine, "dispose", dispose_spy)

    monkeypatch.setattr(
        "medsupply_guardian.main.create_source_engine",
        lambda _settings: engine,
    )

    app = create_app(settings=settings)

    with TestClient(app):
        assert app.state.source_engine is engine

    dispose_spy.assert_called_once()
    assert app.state.source_engine is None