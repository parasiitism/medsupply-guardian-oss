from datetime import date 
from pydantic import BaseModel,ConfigDict,Field

class MedicineBatchCreate(BaseModel):
    """
    Data needed to create one synthetic medicine batch.
    """

    model_config=ConfigDict(extra="forbid",str_strip_whitespace=True)
    item_code:str=Field(min_length=1,max_length=100)
    batch_number:str=Field(min_length=1,max_length=100)
    quantity:int=Field(ge=0)
    expiry_date:date


class MedicineBatchSave(BaseModel):
    """Data required to save a batch for an existing inventory item."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    inventory_id: int = Field(gt=0)
    batch_number: str = Field(min_length=1, max_length=100)
    quantity: int = Field(ge=0)
    expiry_date: date

class MedicineBatchRecord(MedicineBatchSave):
    """A saved batch, including its database ID."""

    id: int