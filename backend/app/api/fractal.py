"""高分辨率分形探索 API 端点（design.md 3.2）。

- GET  /api/fractal/tile      渲染瓦片 PNG（磁盘永久缓存 + immutable 缓存头）
- POST /api/fractal/iteration 单点迭代序列回放
- POST /api/fractal/boxcount  框选区域盒计数维数
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query, Response

from app.core.config import settings
from app.models.fractal import (
    BoxCountRequest,
    BoxCountResponse,
    IterationRequest,
    IterationResponse,
)
from app.services import fractal
from app.utils.png import encode_png

router = APIRouter()


def _tile_cache_path(key: str) -> Path:
    """瓦片磁盘缓存路径（按哈希分桶，避免单目录文件过多）。"""
    base = Path(settings.fractal_cache_dir)
    return base / key[:2] / f"{key}.png"


@router.get("/tile")
def get_tile(
    type: str = Query(default="mandelbrot", description="mandelbrot | julia"),
    x_min: float = Query(...),
    x_max: float = Query(...),
    y_min: float = Query(...),
    y_max: float = Query(...),
    max_iter: int = Query(default=200, ge=1),
    c_real: float = Query(default=0.0),
    c_imag: float = Query(default=0.0),
) -> Response:
    """渲染复平面区域瓦片为 PNG，带磁盘永久缓存。

    瓦片内容由「区域 + 类型 + 迭代次数 + julia 参数」唯一确定，故可永久缓存
    并对客户端声明 immutable（design.md 八）。
    """
    if type not in ("mandelbrot", "julia"):
        raise HTTPException(status_code=422, detail="未知分形类型")
    max_iter = min(max_iter, settings.fractal_max_iter)
    size = settings.fractal_tile_size

    # 缓存键：所有决定像素的参数
    raw = f"{type}|{x_min}|{x_max}|{y_min}|{y_max}|{max_iter}|{c_real}|{c_imag}|{size}"
    key = hashlib.sha1(raw.encode()).hexdigest()
    cache_path = _tile_cache_path(key)

    if cache_path.exists():
        png_bytes = cache_path.read_bytes()
    else:
        rgb = fractal.render_region(
            type, x_min, x_max, y_min, y_max, size, size, max_iter, c_real, c_imag
        )
        png_bytes = encode_png(rgb)
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_bytes(png_bytes)

    return Response(
        content=png_bytes,
        media_type="image/png",
        headers={"Cache-Control": "public, max-age=31536000, immutable"},
    )


@router.post("/iteration", response_model=IterationResponse)
def compute_iteration(req: IterationRequest) -> IterationResponse:
    """单点迭代序列回放（点选某点，展示 z_n 动力学）。"""
    result = fractal.iteration_sequence(
        req.type, req.c_real, req.c_imag, req.max_iter, req.z_real, req.z_imag
    )
    return IterationResponse(**result)  # type: ignore[arg-type]


@router.post("/boxcount", response_model=BoxCountResponse)
def compute_boxcount(req: BoxCountRequest) -> BoxCountResponse:
    """框选区域盒计数分形维数。"""
    result = fractal.box_count_dimension(
        req.type,
        req.x_min,
        req.x_max,
        req.y_min,
        req.y_max,
        min(req.max_iter, settings.fractal_max_iter),
        req.c_real,
        req.c_imag,
        req.resolution,
    )
    return BoxCountResponse(**result)  # type: ignore[arg-type]
