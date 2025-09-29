from __future__ import annotations

from fastapi import APIRouter

from . import competitors, export, pricing, upload

api_router = APIRouter()
api_router.include_router(upload.router)
api_router.include_router(export.router)
api_router.include_router(pricing.router)
api_router.include_router(competitors.router)

__all__ = ["api_router"]
