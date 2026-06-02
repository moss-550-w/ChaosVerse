"""应用配置：通过环境变量 / .env 覆盖默认值。"""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """全局配置。"""

    model_config = SettingsConfigDict(env_file=".env", env_prefix="CHAOS_", extra="ignore")

    app_name: str = "ChaosVerse API"
    debug: bool = True

    # 允许的前端跨域来源（Vite dev server 默认 5173）
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    # 数值计算安全上限，防止单次请求过大
    max_trajectory_steps: int = 20000
    max_return_points: int = 5000

    # 分形瓦片
    fractal_tile_size: int = 256  # 单瓦片像素边长
    fractal_max_iter: int = 1000  # 最大迭代次数上限
    fractal_cache_dir: str = ".cache/fractal"  # 瓦片磁盘缓存目录（永久缓存）


settings = Settings()
