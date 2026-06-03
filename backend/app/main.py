"""FastAPI 应用入口：创建实例、配置 CORS、挂载路由、同源托管前端 SPA。"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.router import api_router
from app.core.config import settings


class SPAStaticFiles(StaticFiles):
    """托管前端 SPA：未命中静态资源时回退 index.html，支持前端 history 路由。"""

    async def get_response(self, path: str, scope):  # type: ignore[override]
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            # 深链接（如 /attractor 刷新）找不到对应文件时回退入口页
            if exc.status_code == 404:
                return await super().get_response("index.html", scope)
            raise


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

    # 生产构建：若存在前端静态产物（Docker 内置于 app/static），同源托管 SPA。
    # 须在 /api、/health、/docs 等路由注册之后挂载，确保它们优先匹配。
    # 本地纯后端开发时该目录不存在，自动跳过，行为保持不变（向下兼容）。
    static_dir = Path(__file__).resolve().parent / "static"
    if static_dir.is_dir():
        app.mount("/", SPAStaticFiles(directory=str(static_dir), html=True), name="spa")

    return app


app = create_app()
