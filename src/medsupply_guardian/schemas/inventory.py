from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class InventoryRecord(BaseModel):
    """An inventory record from the source database."""

    model_config = ConfigDict(extra="forbid")

    id: int
    item_code: str
    quantity: int = Field(ge=0)
    updated_at: datetime