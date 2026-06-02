"""庞加莱映射服务（design.md 3.3）。

复用 ode_solver 积分层，在积分轨迹上检测与给定截面平面的穿越，
线性插值定位精确交点，投影到 2D 截面坐标。并复用单遍贪心聚类
识别周期不动点（周期 1/2/3...）。

截面定义：坐标轴常量平面 `axis = value`（axis ∈ {0:x,1:y,2:z}），
方向 direction ∈ {"up","down","both"} 控制计入哪种穿越。
2D 投影取截面平面内的另两个坐标轴。
"""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

from app.services import ode_solver

# 暂态丢弃比例
_TRANSIENT_FRAC = 0.2
# 聚类半径相对截面尺度比例
_CLUSTER_FRAC = 0.02
# 闭合误差相对截面尺度比例
_CLOSURE_FRAC = 0.03
# 最大识别周期
_MAX_PERIOD = 8

# 各截面轴对应的 2D 投影轴（截面平面内的另两轴）
_PROJ_AXES = {0: (1, 2), 1: (0, 2), 2: (0, 1)}


def _crossings(
    points: NDArray[np.float64],
    axis: int,
    value: float,
    direction: str,
) -> tuple[NDArray[np.float64], NDArray[np.intp]]:
    """检测轨迹与平面 `coord[axis]=value` 的穿越点。

    线性插值定位精确交点。direction 控制方向：
      "up"   仅 coord 上升穿越（前点 < value <= 后点）
      "down" 仅 coord 下降穿越
      "both" 双向均计入

    返回 (交点[M,3], 段起始索引[M])。
    """
    shifted = points[:, axis] - value
    cross_pts: list[NDArray[np.float64]] = []
    cross_idx: list[int] = []
    for i in range(len(shifted) - 1):
        a, b = shifted[i], shifted[i + 1]
        up = a < 0.0 <= b
        down = a > 0.0 >= b
        if direction == "up" and not up:
            continue
        if direction == "down" and not down:
            continue
        if direction == "both" and not (up or down):
            continue
        denom = b - a
        if denom == 0.0:
            continue
        frac = -a / denom
        cross_pts.append(points[i] + frac * (points[i + 1] - points[i]))
        cross_idx.append(i)

    if not cross_pts:
        return np.empty((0, 3)), np.empty((0,), dtype=np.intp)
    return np.asarray(cross_pts), np.asarray(cross_idx, dtype=np.intp)


def _project(points3: NDArray[np.float64], axis: int) -> NDArray[np.float64]:
    """把 3D 交点投影到截面 2D 坐标（取平面内另两轴）。"""
    if points3.size == 0:
        return np.empty((0, 2))
    u, v = _PROJ_AXES[axis]
    return np.stack([points3[:, u], points3[:, v]], axis=1)


def _scale(pts2: NDArray[np.float64]) -> float:
    if pts2.size == 0:
        return 1.0
    span = pts2.max(axis=0) - pts2.min(axis=0)
    return float(np.max(span)) or 1.0


def _cluster_labels(pts2: NDArray[np.float64], radius: float) -> NDArray[np.intp]:
    """单遍贪心聚类，返回每个 2D 点的聚类标签。"""
    labels = np.full(len(pts2), -1, dtype=np.intp)
    centers: list[NDArray[np.float64]] = []
    for i, pt in enumerate(pts2):
        assigned = -1
        for c, center in enumerate(centers):
            if float(np.linalg.norm(pt - center)) <= radius:
                assigned = c
                break
        if assigned < 0:
            centers.append(pt.copy())
            assigned = len(centers) - 1
        labels[i] = assigned
    return labels


def _detect_fixed_points(
    pts2: NDArray[np.float64],
) -> list[dict[str, object]]:
    """对截面点集识别周期不动点。

    返回 [{period, point:[u,v]}]，按周期升序去重。
    复用与 periodic 服务一致的「间隔 p 回到同一聚类且闭合」判据。
    """
    if len(pts2) < 4:
        return []
    scale = _scale(pts2)
    radius = scale * _CLUSTER_FRAC
    closure = scale * _CLOSURE_FRAC
    labels = _cluster_labels(pts2, radius)

    found: list[dict[str, object]] = []
    seen: set[int] = set()
    for p in range(1, _MAX_PERIOD + 1):
        if len(pts2) <= p:
            break
        deltas = np.linalg.norm(pts2[p:] - pts2[:-p], axis=1)
        same = labels[p:] == labels[:-p]
        closed = deltas < closure
        match = same & closed
        if match.mean() < 0.4:
            continue
        base = _reduce_period(p, seen)
        if base in seen:
            continue
        seen.add(base)
        first = int(np.argmax(match))
        pt = pts2[first]
        found.append({"period": base, "point": [float(pt[0]), float(pt[1])]})
    return found


def _reduce_period(p: int, seen: set[int]) -> int:
    for q in sorted(seen):
        if q > 0 and p % q == 0:
            return q
    return p


def section(
    system: str,
    params: dict[str, float] | None,
    initial: list[float] | None,
    axis: int,
    value: float,
    direction: str = "up",
    num_crossings: int = 300,
    steps: int = 12000,
    dt: float = 0.01,
) -> dict[str, object]:
    """计算庞加莱截面点集与周期不动点（design.md 3.3）。

    Returns:
        {
          points: [[u,v],...],          # 2D 截面点
          points3d: [[x,y,z],...],      # 对应 3D 交点（供左视图高亮）
          axis, value, proj: [u_axis, v_axis],
          periodic: [{period, point:[u,v]}]
        }
    """
    _times, pts = ode_solver.integrate(system, params, initial, steps, dt)
    start = int(len(pts) * _TRANSIENT_FRAC)
    pts = pts[start:]

    cross3d, _idx = _crossings(pts, axis, value, direction)
    if len(cross3d) > num_crossings:
        cross3d = cross3d[:num_crossings]
    pts2 = _project(cross3d, axis)

    u, v = _PROJ_AXES[axis]
    return {
        "points": pts2.tolist(),
        "points3d": cross3d.tolist(),
        "axis": axis,
        "value": value,
        "proj": [u, v],
        "periodic": _detect_fixed_points(pts2),
    }


def seed(
    system: str,
    params: dict[str, float] | None,
    seed_point: list[float],
    axis: int,
    value: float,
    direction: str = "up",
    num_crossings: int = 80,
    steps: int = 12000,
    dt: float = 0.01,
) -> dict[str, object]:
    """从截面上一点播种，返回后续穿越点序列（design.md 3.3 截面点击播种）。

    seed_point 为完整 3D 初值（前端依据截面坐标 + 平面常量构造），
    自该点积分并收集后续穿越，按发生顺序返回，便于前端动态生长绘制。
    """
    _times, pts = ode_solver.integrate(system, params, seed_point, steps, dt)
    cross3d, _idx = _crossings(pts, axis, value, direction)
    if len(cross3d) > num_crossings:
        cross3d = cross3d[:num_crossings]
    pts2 = _project(cross3d, axis)
    return {
        "points": pts2.tolist(),
        "points3d": cross3d.tolist(),
    }
