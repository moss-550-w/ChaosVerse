"""吸引子模块 API 出入参模型。"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

SystemType = Literal["lorenz", "chen", "rossler"]


class TrajectoryRequest(BaseModel):
    """轨迹计算请求。"""

    type: SystemType = "lorenz"
    params: dict[str, float] | None = Field(
        default=None, description="覆盖默认参数；未知键忽略"
    )
    initial: list[float] | None = Field(
        default=None, description="初值 [x,y,z]，None 取系统默认", min_length=3, max_length=3
    )
    steps: int = Field(default=5000, ge=2, le=20000, description="采样点数")
    dt: float = Field(default=0.01, gt=0.0, le=1.0, description="采样步长，总时长=steps*dt")


class TrajectoryResponse(BaseModel):
    """轨迹计算响应（点数已降采样至 ≤5000）。"""

    id: str = Field(description="参数哈希，便于前端关联/缓存")
    type: SystemType
    points: list[list[float]] = Field(description="轨迹点 [[x,y,z],...]")
    times: list[float] = Field(description="对应时间戳")


class PerturbRequest(TrajectoryRequest):
    """扰动注入请求：在基轨迹 inject_step 处分叉。"""

    inject_step: int = Field(ge=0, description="注入步索引")
    delta: float = Field(default=1.0e-6, gt=0.0, le=1.0, description="扰动幅度")


class PerturbResponse(BaseModel):
    """扰动支线响应。"""

    id: str
    type: SystemType
    points: list[list[float]]
    times: list[float]
    inject_step: int


class SystemDefaults(BaseModel):
    """单个系统的默认参数与初值。"""

    type: SystemType
    params: dict[str, float]
    initial: list[float]


class PeriodicRequest(BaseModel):
    """周期轨道探测请求。"""

    type: SystemType = "lorenz"
    params: dict[str, float] | None = Field(default=None, description="覆盖默认参数；未知键忽略")
    initial: list[float] | None = Field(
        default=None, description="初值 [x,y,z]，None 取系统默认", min_length=3, max_length=3
    )
    steps: int = Field(default=8000, ge=1000, le=20000, description="积分采样点数")
    dt: float = Field(default=0.01, gt=0.0, le=1.0, description="采样步长")


class PeriodicOrbit(BaseModel):
    """单条候选周期轨道。"""

    period: int = Field(description="周期数（庞加莱穿越次数）")
    points: list[list[float]] = Field(description="一个周期的 3D 采样点 [[x,y,z],...]")


class PeriodicResponse(BaseModel):
    """周期轨道探测响应。"""

    type: SystemType
    orbits: list[PeriodicOrbit] = Field(default_factory=list)
