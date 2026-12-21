from fastapi import Request
from fastapi.responses import JSONResponse


class InventoryNotFoundError(Exception):
    """Raised when a requested inventory item cannot be found."""


async def inventory_not_found_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    """Return a consistent response for a missing inventory item."""

    return JSONResponse(
        status_code=404,
        content={
            "error": {
                "code": "INVENTORY_NOT_FOUND",
                "message": "The requested inventory item was not found.",
            }
        },
    )