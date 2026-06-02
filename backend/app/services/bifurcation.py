"""分岔图与参数扫描服务（design.md 3.4）。

- 一维映射分岔扫描：对参数区间逐点迭代，丢弃暂态后采样吸引子值。
- 最大 Lyapunov 指数：基于导数对数平均（一维映射解析/数值导数）。
- Lyapunov 双参数热力图：二维参数网格并行扫描。
- 支持预置映射（logistic 等）与自定义映射（经 safe_expr 沙箱编译）。

所有迭代均向量化：同一参数下用多条初值并行，或对整个参数数组一次性迭代。
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
from numpy.typing import NDArray

MapFn = Callable[[NDArray[np.float64], float], NDArray[np.float64]]


def _logistic(x: NDArray[np.float64], r: float) -> NDArray[np.float64]:
    return r * x * (1.0 - x)


def _sine(x: NDArray[np.float64], r: float) -> NDArray[np.float64]:
    return r * np.sin(np.pi * x)


def _cubic(x: NDArray[np.float64], r: float) -> NDArray[np.float64]:
    return r * x * (1.0 - x * x)


# 预置映射注册表：名称 -> (映射函数, 默认 x0, 推荐参数范围)
PRESETS: dict[str, dict[str, object]] = {
    "logistic": {"fn": _logistic, "x0": 0.5, "range": (2.5, 4.0)},
    "sine": {"fn": _sine, "x0": 0.5, "range": (0.5, 1.0)},
    "cubic": {"fn": _cubic, "x0": 0.5, "range": (1.5, 3.0)},
}


def get_preset(name: str) -> MapFn:
    spec = PRESETS.get(name)
    if spec is None:
        raise KeyError(f"未知映射: {name}")
    return spec["fn"]  # type: ignore[return-value]


def scan(
    fn: MapFn,
    r_min: float,
    r_max: float,
    steps: int,
    x0: float = 0.5,
    transient: int = 300,
    samples: int = 100,
) -> list[list[float]]:
    """分岔扫描：对 [r_min, r_max] 上 steps 个参数点迭代映射。

    丢弃前 transient 次（暂态），再采样后 samples 个吸引子值。
    向量化：所有 r 同时迭代（x 为长度 steps 的数组）。

    Returns:
        [[r, x], ...] 散点列表（已对发散点过滤）。
    """
    rs = np.linspace(r_min, r_max, steps)
    x = np.full(steps, x0, dtype=np.float64)

    # 暂态
    for _ in range(transient):
        x = fn(x, rs)  # type: ignore[arg-type]
        np.clip(x, -1e6, 1e6, out=x)

    data: list[list[float]] = []
    for _ in range(samples):
        x = fn(x, rs)  # type: ignore[arg-type]
        np.clip(x, -1e6, 1e6, out=x)
        finite = np.isfinite(x)
        for r_val, x_val in zip(rs[finite], x[finite], strict=False):
            data.append([float(r_val), float(x_val)])
    return data


def _lyapunov_1d(
    fn: MapFn,
    rs: NDArray[np.float64],
    x0: float = 0.5,
    transient: int = 200,
    n: int = 400,
    eps: float = 1e-7,
) -> NDArray[np.float64]:
    """对一组参数 rs 计算一维映射的最大 Lyapunov 指数（向量化）。

    用数值导数 |f'(x)| ≈ |f(x+eps)-f(x)| / eps，累加 log|f'| 取平均。
    返回与 rs 等长的 Lyapunov 指数数组。

    注：x0=0.5 恰为 logistic 的临界点，在满映射 r=4 处会迭代到不动点 0
    而给出错误的 λ。故对接近 0.5 的初值施加微小偏移避开退化轨道。
    """
    if abs(x0 - 0.5) < 1e-9:
        x0 = 0.5 + 1e-3
    x = np.full(rs.shape, x0, dtype=np.float64)
    for _ in range(transient):
        x = fn(x, rs)  # type: ignore[arg-type]
        np.clip(x, -1e6, 1e6, out=x)

    lyap = np.zeros(rs.shape, dtype=np.float64)
    for _ in range(n):
        fx = fn(x, rs)  # type: ignore[arg-type]
        fxe = fn(x + eps, rs)  # type: ignore[arg-type]
        deriv = np.abs((fxe - fx) / eps)
        deriv = np.where(deriv > 1e-12, deriv, 1e-12)
        lyap += np.log(deriv)
        x = fx
        np.clip(x, -1e6, 1e6, out=x)
    return lyap / n


def lyapunov_curve(
    fn: MapFn,
    r_min: float,
    r_max: float,
    steps: int,
    x0: float = 0.5,
) -> list[list[float]]:
    """一维参数上的最大 Lyapunov 指数曲线 [[r, lambda], ...]。"""
    rs = np.linspace(r_min, r_max, steps)
    lyap = _lyapunov_1d(fn, rs, x0)
    return [[float(r), float(l)] for r, l in zip(rs, lyap, strict=False)]


def lyapunov_heatmap(
    fn: MapFn,
    p1_min: float,
    p1_max: float,
    p2_min: float,
    p2_max: float,
    res1: int,
    res2: int,
    x0: float = 0.5,
) -> dict[str, object]:
    """双参数 Lyapunov 热力图（design.md 3.4 参数敏感性热力图）。

    p1 作为映射参数 r，p2 作为初值族（此处简化：p2 调制 x0），
    返回二维网格 grid[res2][res1] 的最大 Lyapunov 指数。

    注：一维映射只有单一参数 r。为构造「双参数」热力图，
    将 p2 解释为另一可变量——这里用作 x0 的扫描，呈现初值对收敛性的影响。
    """
    p1s = np.linspace(p1_min, p1_max, res1)
    grid: list[list[float]] = []
    for j in range(res2):
        x0_j = p2_min + (p2_max - p2_min) * (j / max(res2 - 1, 1))
        row = _lyapunov_1d(fn, p1s, x0=x0_j, transient=150, n=250)
        grid.append([float(v) for v in row])
    return {
        "grid": grid,
        "p1_range": [p1_min, p1_max],
        "p2_range": [p2_min, p2_max],
        "res1": res1,
        "res2": res2,
    }
