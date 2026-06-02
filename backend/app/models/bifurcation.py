"""分岔图与参数扫描模块 API 出入参模型。"""

from __future__ import annotations

from pydantic import BaseModel, Field


class ScanRequest(BaseModel):
    """预置映射分岔扫描请求。"""

    map: str = Field(default="logistic", description="预置映射名 logistic/sine/cubic")
    r_min: float = Field(default=2.5)
    r_max: float = Field(default=4.0)
    steps: int = Field(default=800, ge=50, le=3000, description="参数采样点数")
    x0: float = Field(default=0.5)
    transient: int = Field(default=300, ge=0, le=2000, description="丢弃的暂态迭代数")
    samples: int = Field(default=100, ge=1, le=500, description="采样的吸引子值数")


class ScanResponse(BaseModel):
    """分岔扫描响应。"""

    data: list[list[float]] = Field(description="散点 [[r,x],...]")
    lyapunov: list[list[float]] = Field(
        default_factory=list, description="最大 Lyapunov 曲线 [[r,lambda],...]"
    )


class CustomScanRequest(BaseModel):
    """自定义映射分岔扫描请求（表达式经安全沙箱校验）。"""

    expression: str = Field(description="形如 r * x * (1 - x) 的一维映射，变量 x,r")
    r_min: float = Field(default=0.0)
    r_max: float = Field(default=4.0)
    steps: int = Field(default=800, ge=50, le=3000)
    x0: float = Field(default=0.5)
    transient: int = Field(default=300, ge=0, le=2000)
    samples: int = Field(default=100, ge=1, le=500)


class HeatmapRequest(BaseModel):
    """Lyapunov 双参数热力图请求。"""

    map: str = Field(default="logistic")
    p1_min: float = Field(default=2.5, description="参数 r 范围下界")
    p1_max: float = Field(default=4.0)
    p2_min: float = Field(default=0.05, description="初值 x0 范围下界")
    p2_max: float = Field(default=0.95)
    res1: int = Field(default=120, ge=16, le=400, description="r 方向分辨率")
    res2: int = Field(default=80, ge=16, le=300, description="x0 方向分辨率")


class HeatmapResponse(BaseModel):
    """Lyapunov 热力图响应。"""

    grid: list[list[float]] = Field(description="grid[res2][res1] 的最大 Lyapunov 指数")
    p1_range: list[float]
    p2_range: list[float]
    res1: int
    res2: int
