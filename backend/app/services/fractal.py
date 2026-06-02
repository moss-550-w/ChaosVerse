"""分形计算服务（纯 NumPy 向量化）。

design.md 3.2 高分辨率分形探索：
- Mandelbrot / Julia 集逃逸迭代（复数网格向量化，无 Numba 依赖）
- 平滑着色（normalized iteration count）+ HSV 循环配色
- 单点迭代序列 z_n（点选回放）
- 盒计数分形维数（框选区域）

性能：256×256 瓦片在纯 NumPy 下约 10-50ms，配合磁盘缓存命中后近乎零成本。
"""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

FractalType = str  # "mandelbrot" | "julia"

# 逃逸半径：|z| 超过即视为逃逸；取 2 的较大倍数以保证平滑着色连续
_ESCAPE_RADIUS = 4.0
_LOG2 = np.log(2.0)


def _escape_iterations(
    c: NDArray[np.complex128],
    z0: NDArray[np.complex128],
    max_iter: int,
) -> tuple[NDArray[np.float64], NDArray[np.bool_]]:
    """向量化逃逸迭代，返回 (平滑迭代次数[H,W], 是否逃逸[H,W])。

    z_{n+1} = z_n^2 + c。用 normalized iteration count 做连续平滑：
    n + 1 - log(log|z|)/log2。仅在「尚未逃逸」的子集上迭代，逃逸点
    一旦确定即从活跃集移除，避免对已逃逸点重复运算（大幅加速）。
    """
    shape = c.shape
    c_flat = c.ravel()
    z_flat = z0.ravel().astype(np.complex128).copy()

    escape_n = np.full(c_flat.shape, float(max_iter), dtype=np.float64)
    escaped = np.zeros(c_flat.shape, dtype=bool)
    # 活跃点索引（指向原扁平数组）
    active_idx = np.arange(c_flat.size)
    z = z_flat[active_idx]
    c_active = c_flat[active_idx]

    r2 = _ESCAPE_RADIUS * _ESCAPE_RADIUS
    for n in range(max_iter):
        z = z * z + c_active
        mag2 = z.real * z.real + z.imag * z.imag
        newly = mag2 > r2
        if newly.any():
            idx = active_idx[newly]
            mag = np.sqrt(mag2[newly])
            escape_n[idx] = n + 1 - np.log(np.log(mag)) / _LOG2
            escaped[idx] = True
            # 收缩活跃集
            keep = ~newly
            active_idx = active_idx[keep]
            z = z[keep]
            c_active = c_active[keep]
        if active_idx.size == 0:
            break

    return escape_n.reshape(shape), escaped.reshape(shape)


def _colorize(
    smooth: NDArray[np.float64],
    escaped: NDArray[np.bool_],
    max_iter: int,
) -> NDArray[np.uint8]:
    """把平滑迭代次数映射为 RGB（HSV 循环配色），集内点为黑色。

    返回形状 [H, W, 3] 的 uint8 数组。
    """
    h, w = smooth.shape
    # 归一化到 [0,1) 并循环：色相随迭代次数循环
    t = np.zeros_like(smooth)
    t[escaped] = smooth[escaped] / max_iter
    hue = (0.95 + 10.0 * t) % 1.0  # 循环色相
    sat = np.where(escaped, 0.7, 0.0)
    val = np.where(escaped, 1.0, 0.0)  # 集内（未逃逸）为黑

    rgb = _hsv_to_rgb(hue, sat, val)
    return (rgb * 255).astype(np.uint8)


def _hsv_to_rgb(
    h: NDArray[np.float64], s: NDArray[np.float64], v: NDArray[np.float64]
) -> NDArray[np.float64]:
    """向量化 HSV→RGB，输入/输出均在 [0,1]。返回 [...,3]。"""
    i = np.floor(h * 6.0).astype(int)
    f = h * 6.0 - i
    p = v * (1.0 - s)
    q = v * (1.0 - f * s)
    t = v * (1.0 - (1.0 - f) * s)
    i = i % 6

    r = np.select([i == 0, i == 1, i == 2, i == 3, i == 4, i == 5], [v, q, p, p, t, v])
    g = np.select([i == 0, i == 1, i == 2, i == 3, i == 4, i == 5], [t, v, v, q, p, p])
    b = np.select([i == 0, i == 1, i == 2, i == 3, i == 4, i == 5], [p, p, t, v, v, q])
    return np.stack([r, g, b], axis=-1)


def render_region(
    fractal: FractalType,
    x_min: float,
    x_max: float,
    y_min: float,
    y_max: float,
    width: int,
    height: int,
    max_iter: int,
    c_real: float = 0.0,
    c_imag: float = 0.0,
) -> NDArray[np.uint8]:
    """渲染复平面矩形区域为 RGB 图像 [H,W,3] uint8。

    Args:
        fractal: "mandelbrot" 或 "julia"。
        x_min..y_max: 复平面区域边界（实部 x，虚部 y）。
        width, height: 输出像素尺寸。
        max_iter: 最大迭代次数。
        c_real, c_imag: julia 集的固定参数 c（mandelbrot 忽略）。
    """
    xs = np.linspace(x_min, x_max, width)
    ys = np.linspace(y_min, y_max, height)
    gx, gy = np.meshgrid(xs, ys)
    grid = gx + 1j * gy

    if fractal == "julia":
        c = np.full(grid.shape, complex(c_real, c_imag), dtype=np.complex128)
        z0 = grid
    else:  # mandelbrot
        c = grid
        z0 = np.zeros_like(grid)

    smooth, escaped = _escape_iterations(c, z0, max_iter)
    return _colorize(smooth, escaped, max_iter)


def iteration_sequence(
    fractal: FractalType,
    c_real: float,
    c_imag: float,
    max_iter: int,
    z_real: float = 0.0,
    z_imag: float = 0.0,
) -> dict[str, object]:
    """单点迭代序列回放（design.md 3.2 点选迭代回放）。

    对 mandelbrot：z0=0，c=(c_real,c_imag)。
    对 julia：z0=(z_real,z_imag)，c 为给定固定值。
    返回 {z: [[re,im],...], escaped: bool, period: int|None, escape_step: int|None}。
    """
    c = complex(c_real, c_imag)
    z = complex(z_real, z_imag) if fractal == "julia" else 0j

    seq: list[list[float]] = [[z.real, z.imag]]
    escaped = False
    escape_step: int | None = None
    r2 = _ESCAPE_RADIUS * _ESCAPE_RADIUS

    for n in range(max_iter):
        z = z * z + c
        seq.append([z.real, z.imag])
        if z.real * z.real + z.imag * z.imag > r2:
            escaped = True
            escape_step = n + 1
            break

    period = None if escaped else _detect_period(seq)
    return {
        "z": seq,
        "escaped": escaped,
        "period": period,
        "escape_step": escape_step,
    }


def _detect_period(seq: list[list[float]], tol: float = 1e-4) -> int | None:
    """检测收敛序列尾部的周期（不动点=1，2-循环=2...）。"""
    if len(seq) < 4:
        return None
    tail = np.asarray(seq[-min(64, len(seq)) :])
    last = tail[-1]
    for p in range(1, min(16, len(tail) // 2)):
        ref = tail[-1 - p]
        if np.hypot(last[0] - ref[0], last[1] - ref[1]) < tol:
            return p
    return None


def box_count_dimension(
    fractal: FractalType,
    x_min: float,
    x_max: float,
    y_min: float,
    y_max: float,
    max_iter: int,
    c_real: float = 0.0,
    c_imag: float = 0.0,
    resolution: int = 512,
) -> dict[str, object]:
    """盒计数分形维数（design.md 3.2 盒计数分形维度）。

    在区域内以 resolution×resolution 采样判定「边界点」（逃逸但接近阈值的点），
    对一系列盒子尺寸统计非空盒子数 N(ε)，线性拟合 log N ~ -D log ε 得维数 D。

    返回 {dimension: float, loglog_data: [[log(1/eps), log(N)],...]}。
    """
    smooth, escaped = _escape_iterations(
        *_grid_for(fractal, x_min, x_max, y_min, y_max, resolution, resolution, c_real, c_imag),
        max_iter,
    )
    # 边界集合：处于「集合边缘」的像素——逃逸时间落在中高区间
    norm = smooth / max_iter
    boundary = escaped & (norm > 0.05) & (norm < 0.95)

    sizes = [2, 4, 8, 16, 32, 64]
    loglog: list[list[float]] = []
    for box in sizes:
        if box >= resolution:
            continue
        n_boxes = resolution // box
        count = 0
        for by in range(n_boxes):
            for bx in range(n_boxes):
                block = boundary[by * box : (by + 1) * box, bx * box : (bx + 1) * box]
                if block.any():
                    count += 1
        if count > 0:
            eps = box / resolution
            loglog.append([float(np.log(1.0 / eps)), float(np.log(count))])

    dimension = 0.0
    if len(loglog) >= 2:
        arr = np.asarray(loglog)
        slope, _ = np.polyfit(arr[:, 0], arr[:, 1], 1)
        dimension = float(slope)

    return {"dimension": dimension, "loglog_data": loglog}


def _grid_for(
    fractal: FractalType,
    x_min: float,
    x_max: float,
    y_min: float,
    y_max: float,
    width: int,
    height: int,
    c_real: float,
    c_imag: float,
) -> tuple[NDArray[np.complex128], NDArray[np.complex128]]:
    """构造逃逸迭代所需的 (c, z0) 网格。"""
    xs = np.linspace(x_min, x_max, width)
    ys = np.linspace(y_min, y_max, height)
    gx, gy = np.meshgrid(xs, ys)
    grid = gx + 1j * gy
    if fractal == "julia":
        c = np.full(grid.shape, complex(c_real, c_imag), dtype=np.complex128)
        return c, grid
    return grid, np.zeros_like(grid)
