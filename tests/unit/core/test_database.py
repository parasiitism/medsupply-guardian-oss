import pytest
from pydantic import SecretStr
from sqlalchemy import text

from medsupply_guardian.core.config import Settings
from medsupply_guardian.core.database import create_source_engine


def test_source_engine_can_execute_a_query() -> None:
    settings = Settings(
        source_database_url=SecretStr("sqlite:///:memory:"),
    )
    engine = create_source_engine(settings)

    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1"))
            assert result.scalar_one() == 1
    finally:
        engine.dispose()


def test_source_engine_requires_database_url() -> None:
    settings = Settings(source_database_url=None)

    with pytest.raises(ValueError, match="Source database URL is not configured"):
        create_source_engine(settings)