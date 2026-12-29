from fastapi import APIRouter

from medsupply_guardian.api.v1.inventory import router as inventory_router
from medsupply_guardian.api.v1.medicine import router as medicine_router


api_v1_router = APIRouter()
api_v1_router.include_router(inventory_router)
api_v1_router.include_router(medicine_router)