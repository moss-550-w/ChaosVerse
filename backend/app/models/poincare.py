"""庞加莱映射模块 API 出入参模型。"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

SystemType = Literal["lorenz", "chen", "rossler"]
Axis = Literal[0, 1, 2]
Direction = Literal["up", "down", "both"]


class SectionRequest(BaseModel):
    """庞加莱截面计算请求。"""

    type: SystemType = "lorenz"
    params: dict[str, float] | None = Field(default=None, description="覆盖默认参数；未知键忽略")
    initial: list[float] | None = Field(
        default=None, min_length=3, max_length=3, description="初值 [x,y,z]"
    )
    axis: Axis = Field(default=2, description="截面法向轴 0:x 1:y 2:z")
    value: float = Field(default=27.0, description="截面常量值 coord[axis]=value")
    direction: Direction = Field(default="up", description="穿越方向")
    num_crossings: int = Field(default=300, ge=1, le=2000, description="最多返回穿越点数")
    steps: int = Field(default=12000, ge=1000, le=20000)
    dt: float = Field(default=0.01, gt=0.0, le=1.0)


class PeriodicFixedPoint(BaseModel):
    """截面上的周期不动点。"""

    period: int
    point: list[float] = Field(description="2D 截面坐标 [u,v]")


class SectionResponse(BaseModel):
    """庞加莱截面响应。"""

    points: list[list[float]] = Field(description="2D 截面点 [[u,v],...]")
    points3d: list[list[float]] = Field(description="对应 3D 交点 [[x,y,z],...]")
    axis: int
    value: float
    proj: list[int] = Field(description="2D 投影轴 [u_axis, v_axis]")
    periodic: list[PeriodicFixedPoint] = Field(default_factory=list)


class SeedRequest(BaseModel):
    """截面点击播种请求。"""

    type: SystemType = "lorenz"
    params: dict[str, float] | None = None
    seed_point: list[float] = Field(min_length=3, max_length=3, description="3D 播种初值")
    axis: Axis = 2
    value: float = 27.0
    direction: Direction = "up"
    num_crossings: int = Field(default=80, ge=1, le=500)
    steps: int = Field(default=12000, ge=1000, le=20000)
    dt: float = Field(default=0.01, gt=0.0, le=1.0)


class SeedResponse(BaseModel):
    """播种序列响应。"""

    points: list[list[float]]
    points3d: list[list[float]]
