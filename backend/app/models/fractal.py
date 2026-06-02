"""分形模块 API 出入参模型。"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

FractalType = Literal["mandelbrot", "julia"]


class IterationRequest(BaseModel):
    """单点迭代序列请求（点选回放）。"""

    type: FractalType = "mandelbrot"
    c_real: float = Field(description="参数 c 实部（mandelbrot 为选点坐标）")
    c_imag: float = Field(description="参数 c 虚部")
    max_iter: int = Field(default=200, ge=1, le=2000, description="最大迭代次数")
    z_real: float = Field(default=0.0, description="julia 集起始 z 实部")
    z_imag: float = Field(default=0.0, description="julia 集起始 z 虚部")


class IterationResponse(BaseModel):
    """单点迭代序列响应。"""

    z: list[list[float]] = Field(description="迭代序列 [[re,im],...]")
    escaped: bool
    period: int | None = Field(default=None, description="收敛周期（未逃逸时）")
    escape_step: int | None = Field(default=None, description="逃逸步数（逃逸时）")


class BoxCountRequest(BaseModel):
    """盒计数维数请求（框选区域）。"""

    type: FractalType = "mandelbrot"
    x_min: float
    x_max: float
    y_min: float
    y_max: float
    max_iter: int = Field(default=100, ge=1, le=2000)
    c_real: float = 0.0
    c_imag: float = 0.0
    resolution: int = Field(default=512, ge=64, le=1024, description="采样分辨率")


class BoxCountResponse(BaseModel):
    """盒计数维数响应。"""

    dimension: float = Field(description="拟合分形维数")
    loglog_data: list[list[float]] = Field(description="[[log(1/eps), log(N)],...]")
