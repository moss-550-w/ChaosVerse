"""聚合各业务模块路由。"""

from __future__ import annotations

from fastapi import APIRouter

from app.api import attractor, bifurcation, fractal, poincare

api_router = APIRouter()
api_router.include_router(attractor.router, prefix="/attractor", tags=["attractor"])
api_router.include_router(fractal.router, prefix="/fractal", tags=["fractal"])
api_router.include_router(poincare.router, prefix="/poincare", tags=["poincare"])
api_router.include_router(bifurcation.router, prefix="/bifurcation", tags=["bifurcation"])
