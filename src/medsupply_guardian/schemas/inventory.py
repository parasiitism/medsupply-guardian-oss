from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class InventoryRecord(BaseModel):
    """An inventory record from the source database."""

    model_config = ConfigDict(extra="forbid")

    id: int
    item_code: str
    quantity: int = Field(ge=0)
    updated_at: datetime

class InventoryCreate(BaseModel):
    """
    Data required to create an inventory record.
    """
    model_config=ConfigDict(extra="forbid",str_strip_whitespace=True)
    item_code:str=Field(min_length=1,max_length=100)
    quantity:int=Field(ge=0)


class InventoryQuantityUpdate(BaseModel):
    """
    Data required to update an item's quantity.
    """
    model_config=ConfigDict(extra="forbid")
    quantity:int=Field(ge=0)

class StockAnalysisResponse(BaseModel):
    """The result of analyzing one inventory item."""

    item_id: int
    item_code: str
    quantity: int = Field(ge=0)
    threshold: int = Field(ge=0)
    status: Literal["low_stock", "stock_ok"]
    explanation: str 

class InventoryThresholdUpdate(BaseModel):
    """
    A new low-stock threshold for one inventory item.
    """
    model_config=ConfigDict(extra="forbid")
    low_stock_threshold:int=Field(ge=0)

    