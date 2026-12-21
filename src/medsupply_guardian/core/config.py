from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# Reads and validates configuration


class Settings(BaseSettings):
    """
    Validated application configuration.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="MSG_",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "MedSupply Guardian"
    app_version: str = "0.1.0"
    environment: Literal["local", "test", "staging", "production"] = "local"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    api_v1_prefix: str = "/api/v1"
    debug: bool = False
    source_database_url: SecretStr | None = None
    extract_source_table: str = Field(
        default="inventory",
        pattern=r"^[A-Za-z_][A-Za-z0-9_]*$",
    )
    extract_batch_size: int = Field(default=500, ge=1, le=10_000)
    extract_output_dir: Path = Path("local-data/extracts")
    extract_state_path: Path = Path("local-data/state/inventory-checkpoint.json")

    service_name: str = Field(
        default="medsupply-guardian-api",
        min_length=1,
        max_length=100,
    )


@lru_cache
def get_settings() -> Settings:
    """Return one cached settings instance per application process."""
    return Settings()
