from fastapi import APIRouter
from app.api.v1.endpoints import router as v1_endpoints_router

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(v1_endpoints_router, tags=["URL Audit Service"])
