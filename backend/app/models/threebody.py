"""三体模块 API 出入参模型。"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Method = Literal["verlet", "yoshida"]


class TrajectoryRequest(BaseModel):
    """三体轨迹积分请求。"""

    masses: list[float] = Field(default=[1.0, 1.0, 1.0], min_length=2, max_length=5)
    positions: list[list[float]] = Field(description="初始位置 [[x,y,z],...]")
    velocities: list[list[float]] = Field(description="初始速度 [[vx,vy,vz],...]")
    steps: int = Field(default=6000, ge=100, le=50000)
    dt: float = Field(default=0.002, gt=0.0, le=0.1)
    method: Method = "verlet"
    record_every: int = Field(default=10, ge=1, le=200)


class TrajectoryResponse(BaseModel):
    """三体轨迹响应。"""

    trajectories: list[list[list[float]]] = Field(description="[body][frame][xyz]")
    times: list[float]
    energy: list[float] = Field(description="各帧总能量")
    energy_drift: float = Field(description="相对初始能量的最大漂移")


class PerturbRequest(TrajectoryRequest):
    """微扰对比请求。"""

    delta: float = Field(default=1.0e-5, gt=0.0, le=1.0)


class PerturbResponse(BaseModel):
    """微扰对比响应。"""

    base: TrajectoryResponse
    perturbed: TrajectoryResponse
    distance: list[float] = Field(description="逐帧两系统位置差范数")
    times: list[float]
    delta: float


class SearchRequest(BaseModel):
    """随机轨道搜索请求。"""

    n_trials: int = Field(default=20, ge=1, le=100)
    steps: int = Field(default=3000, ge=100, le=20000)
    dt: float = Field(default=0.002, gt=0.0, le=0.1)


class OrbitCandidate(BaseModel):
    offset: float
    return_distance: float
    energy_drift: float


class SearchResponse(BaseModel):
    candidates: list[OrbitCandidate] = Field(default_factory=list)


class PresetResponse(BaseModel):
    """预置 8 字轨道。"""

    masses: list[float]
    positions: list[list[float]]
    velocities: list[list[float]]
