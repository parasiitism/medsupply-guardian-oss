from medsupply_guardian.core.config import Settings


def test_settings_accept_environment_variables(monkeypatch) -> None:
    monkeypatch.setenv("MSG_ENVIRONMENT", "test")
    monkeypatch.setenv("MSG_DEBUG", "true")
    monkeypatch.setenv("MSG_SERVICE_NAME", "test-service")

    settings = Settings()

    assert settings.environment == "test"
    assert settings.debug is True
    assert settings.service_name == "test-service"
