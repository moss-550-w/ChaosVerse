"""庞加莱映射实验室 API 端点（design.md 3.3）。"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.models.poincare import (
    PeriodicFixedPoint,
    SectionRequest,
    SectionResponse,
    SeedRequest,
    SeedResponse,
)
from app.services import ode_solver, poincare

router = APIRouter()


@router.post("/section", response_model=SectionResponse)
def compute_section(req: SectionRequest) -> SectionResponse:
    """计算庞加莱截面点集与周期不动点。"""
    try:
        result = poincare.section(
            req.type,
            req.params,
            req.initial,
            req.axis,
            req.value,
            req.direction,
            req.num_crossings,
            req.steps,
            req.dt,
        )
    except ode_solver.DivergenceError:
        raise HTTPException(status_code=422, detail="参数导致系统发散，请调整") from None

    periodic = [PeriodicFixedPoint(**fp) for fp in result["periodic"]]  # type: ignore[arg-type]
    return SectionResponse(
        points=result["points"],  # type: ignore[arg-type]
        points3d=result["points3d"],  # type: ignore[arg-type]
        axis=int(result["axis"]),  # type: ignore[arg-type]
        value=float(result["value"]),  # type: ignore[arg-type]
        proj=result["proj"],  # type: ignore[arg-type]
        periodic=periodic,
    )


@router.post("/seed", response_model=SeedResponse)
def compute_seed(req: SeedRequest) -> SeedResponse:
    """从截面上一点播种，返回后续穿越点序列。"""
    try:
        result = poincare.seed(
            req.type,
            req.params,
            req.seed_point,
            req.axis,
            req.value,
            req.direction,
            req.num_crossings,
            req.steps,
            req.dt,
        )
    except ode_solver.DivergenceError:
        raise HTTPException(status_code=422, detail="参数导致系统发散，请调整") from None

    return SeedResponse(
        points=result["points"],  # type: ignore[arg-type]
        points3d=result["points3d"],  # type: ignore[arg-type]
    )
