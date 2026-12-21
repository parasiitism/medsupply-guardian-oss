from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

from medsupply_guardian.core.config import Settings


def create_source_engine(settings: Settings) -> Engine:
    """Create an engine for the configured source database."""

    if settings.source_database_url is None:
        raise ValueError("Source database URL is not configured.")

    database_url = settings.source_database_url.get_secret_value()

    return create_engine(
        database_url,
        pool_pre_ping=True,
    )