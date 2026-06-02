"""三体彩蛋 API 端点（design.md 3.5）。"""

from __future__ import annotations

from fastapi import APIRouter

from app.models.threebody import (
    OrbitCandidate,
    PerturbRequest,
    PerturbResponse,
    PresetResponse,
    SearchRequest,
    SearchResponse,
    TrajectoryRequest,
    TrajectoryResponse,
)
from app.services import threebody

router = APIRouter()


@router.get("/preset", response_model=PresetResponse)
def get_preset() -> PresetResponse:
    """返回经典 8 字形周期轨道初值。"""
    eight = threebody.figure_eight()
    return PresetResponse(**eight)  # type: ignore[arg-type]


@router.post("/trajectory", response_model=TrajectoryResponse)
def compute_trajectory(req: TrajectoryRequest) -> TrajectoryResponse:
    """辛积分三体轨迹（含能量守恒诊断）。"""
    out = threebody.integrate(
        req.masses, req.positions, req.velocities, req.steps, req.dt, req.method, req.record_every
    )
    return TrajectoryResponse(**out)  # type: ignore[arg-type]


@router.post("/perturb", response_model=PerturbResponse)
def compute_perturb(req: PerturbRequest) -> PerturbResponse:
    """微扰对比沙盒：原始 vs 偏移 delta 的两条轨迹及其分离曲线。"""
    out = threebody.perturb_compare(
        req.masses, req.positions, req.velocities, req.steps, req.dt,
        req.delta, req.method, req.record_every,
    )
    return PerturbResponse(
        base=TrajectoryResponse(**out["base"]),  # type: ignore[arg-type]
        perturbed=TrajectoryResponse(**out["perturbed"]),  # type: ignore[arg-type]
        distance=out["distance"],  # type: ignore[arg-type]
        times=out["times"],  # type: ignore[arg-type]
        delta=float(out["delta"]),  # type: ignore[arg-type]
    )


@router.post("/search_orbits", response_model=SearchResponse)
def search_orbits(req: SearchRequest) -> SearchResponse:
    """随机探索候选周期轨道。"""
    cands = threebody.search_orbits(req.n_trials, req.steps, req.dt)
    return SearchResponse(candidates=[OrbitCandidate(**c) for c in cands])  # type: ignore[arg-type]
