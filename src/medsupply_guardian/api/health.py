from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from medsupply_guardian.core.config import Settings, get_settings
from medsupply_guardian.schemas.health import HealthResponse, ReadinessResponse

router = APIRouter(prefix="/health", tags=["health"])

# Defines health API endpoints


@router.get(
    "/live",
    response_model=HealthResponse,
    summary="Check whether the API process is alive",
)
async def liveness(
    request: Request,
    settings: Annotated[Settings, Depends(get_settings)],
) -> HealthResponse:
    return HealthResponse(
        status="ok",
        service=settings.service_name,
        version=settings.app_version,
        environment=settings.environment,
    )


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    summary="Check whether the API can serve requests",
)
async def readiness(
    request: Request,
    response: Response,
    settings: Annotated[Settings, Depends(get_settings)],
) -> ReadinessResponse:
    is_ready = getattr(request.app.state, "is_ready", False)

    if not is_ready:
        response.status_code = 503
        return ReadinessResponse(
            status="not_ready",
            service=settings.service_name,
            version=settings.app_version,
            environment=settings.environment,
            dependencies={"application": "not_configured"},
        )
    return ReadinessResponse(
        status="ok",
        service=settings.service_name,
        version=settings.app_version,
        environment=settings.environment,
        dependencies={"application": "ready"},
    )
