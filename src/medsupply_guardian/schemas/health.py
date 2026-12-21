from typing import Literal

from pydantic import BaseModel, ConfigDict

# Defines the shape of health response


class HealthResponse(BaseModel):
    """Operational health response."""

    model_config = ConfigDict(extra="forbid")
    status: Literal["ok"]
    service: str
    version: str
    environment: str


class ReadinessResponse(BaseModel):
    """
    Readiness response with dependency state.
    """

    model_config = ConfigDict(extra="forbid")

    status: Literal["ok", "not_ready"]
    service: str
    version: str
    environment: str
    dependencies: dict[str, Literal["ready", "not_configured"]]
