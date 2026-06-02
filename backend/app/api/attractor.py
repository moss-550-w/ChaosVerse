"""3D 吸引子实验室 API 端点。"""

from __future__ import annotations

import hashlib
import json

from fastapi import APIRouter, HTTPException

from app.core.config import settings
from app.models.attractor import (
    PerturbRequest,
    PerturbResponse,
    PeriodicOrbit,
    PeriodicRequest,
    PeriodicResponse,
    SystemDefaults,
    TrajectoryRequest,
    TrajectoryResponse,
)
from app.services import ode_solver, periodic
from app.utils.downsample import downsample

router = APIRouter()


def _hash_request(payload: dict[str, object]) -> str:
    """对请求参数做稳定哈希，作为轨迹 id（便于前端关联/后期缓存）。"""
    raw = json.dumps(payload, sort_keys=True, default=str).encode()
    return hashlib.sha1(raw).hexdigest()[:16]


@router.get("/systems", response_model=list[SystemDefaults])
def list_systems() -> list[SystemDefaults]:
    """列出可用系统及其默认参数 / 初值，供前端初始化界面。"""
    result: list[SystemDefaults] = []
    for name in ode_solver.SYSTEMS:
        d = ode_solver.get_defaults(name)
        result.append(SystemDefaults(type=name, params=d["params"], initial=d["initial"]))  # type: ignore[arg-type]
    return result


@router.post("/trajectory", response_model=TrajectoryResponse)
def compute_trajectory(req: TrajectoryRequest) -> TrajectoryResponse:
    """计算单条吸引子轨迹（降采样至 ≤5000 点）。"""
    try:
        times, points = ode_solver.integrate(
            req.type, req.params, req.initial, req.steps, req.dt
        )
    except ode_solver.DivergenceError:
        raise HTTPException(status_code=422, detail="参数导致系统发散，请调整") from None

    times, points = downsample(times, points, settings.max_return_points)
    return TrajectoryResponse(
        id=_hash_request(req.model_dump()),
        type=req.type,
        points=points.tolist(),
        times=times.tolist(),
    )


@router.post("/perturb", response_model=PerturbResponse)
def compute_perturb(req: PerturbRequest) -> PerturbResponse:
    """在基轨迹 inject_step 处注入扰动，返回分叉支线。"""
    try:
        times, points = ode_solver.perturb(
            req.type, req.params, req.initial, req.steps, req.dt, req.inject_step, req.delta
        )
    except ode_solver.DivergenceError:
        raise HTTPException(status_code=422, detail="参数导致系统发散，请调整") from None

    times, points = downsample(times, points, settings.max_return_points)
    return PerturbResponse(
        id=_hash_request(req.model_dump()),
        type=req.type,
        points=points.tolist(),
        times=times.tolist(),
        inject_step=req.inject_step,
    )


@router.post("/periodic", response_model=PeriodicResponse)
def find_periodic(req: PeriodicRequest) -> PeriodicResponse:
    """探测低周期轨道（庞加莱截面聚类）。"""
    try:
        raw = periodic.find_periodic_orbits(
            req.type, req.params, req.initial, req.steps, req.dt
        )
    except ode_solver.DivergenceError:
        raise HTTPException(status_code=422, detail="参数导致系统发散，请调整") from None

    orbits = [PeriodicOrbit(period=int(o["period"]), points=o["points"]) for o in raw]  # type: ignore[arg-type]
    return PeriodicResponse(type=req.type, orbits=orbits)
