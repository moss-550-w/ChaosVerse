"""分岔图与参数扫描 API 端点（design.md 3.4）。"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.models.bifurcation import (
    CustomScanRequest,
    HeatmapRequest,
    HeatmapResponse,
    ScanRequest,
    ScanResponse,
)
from app.services import bifurcation
from app.services.safe_expr import UnsafeExpressionError, compile_map

router = APIRouter()


@router.post("/scan", response_model=ScanResponse)
def compute_scan(req: ScanRequest) -> ScanResponse:
    """预置映射分岔扫描 + 最大 Lyapunov 曲线。"""
    try:
        fn = bifurcation.get_preset(req.map)
    except KeyError:
        raise HTTPException(status_code=422, detail=f"未知映射: {req.map}") from None

    data = bifurcation.scan(
        fn, req.r_min, req.r_max, req.steps, req.x0, req.transient, req.samples
    )
    lyap = bifurcation.lyapunov_curve(fn, req.r_min, req.r_max, min(req.steps, 600), req.x0)
    return ScanResponse(data=data, lyapunov=lyap)


@router.post("/custom", response_model=ScanResponse)
def compute_custom(req: CustomScanRequest) -> ScanResponse:
    """自定义映射分岔扫描（表达式经 AST 白名单安全沙箱）。"""
    try:
        fn = compile_map(req.expression)
    except UnsafeExpressionError as exc:
        raise HTTPException(status_code=422, detail=f"表达式不被允许: {exc}") from None

    data = bifurcation.scan(
        fn, req.r_min, req.r_max, req.steps, req.x0, req.transient, req.samples
    )
    return ScanResponse(data=data, lyapunov=[])


@router.post("/lyapunov_heatmap", response_model=HeatmapResponse)
def compute_heatmap(req: HeatmapRequest) -> HeatmapResponse:
    """双参数 Lyapunov 热力图。"""
    try:
        fn = bifurcation.get_preset(req.map)
    except KeyError:
        raise HTTPException(status_code=422, detail=f"未知映射: {req.map}") from None

    result = bifurcation.lyapunov_heatmap(
        fn, req.p1_min, req.p1_max, req.p2_min, req.p2_max, req.res1, req.res2
    )
    return HeatmapResponse(**result)  # type: ignore[arg-type]
