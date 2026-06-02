"""FastAPI 应用入口：创建实例、配置 CORS、挂载路由。"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import settings


def create_app() -> FastAPI:
    """构建并返回 FastAPI 应用实例。"""
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="混沌视界（ChaosVerse）数值计算后端",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router, prefix="/api")

    @app.get("/health", tags=["system"])
    def health() -> dict[str, str]:
        """健康检查。"""
        return {"status": "ok", "app": settings.app_name}

    return app


app = create_app()
