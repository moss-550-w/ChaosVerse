"""周期轨道探测服务。

design.md 3.1「周期轨道自动探测」：对吸引子轨迹做庞加莱截面，
收集穿越点后用回归映射 + 聚类识别低周期不动点，返回候选周期轨道。

方法（轻量、无外部聚类依赖）：
1. 长时间积分得到稠密轨迹（跳过暂态）。
2. 取庞加莱截面 z = <z>（均值平面），仅记向上穿越（dz/dt > 0）的交点，线性插值定位。
3. 对截面点按欧氏距离做单遍贪心聚类，得到聚类中心。
4. 周期 p 估计：截面点序列中，间隔 p 个穿越后回到同一聚类即判为周期 p。
   对每个候选 p 统计闭合误差，取低周期且误差小者作为周期轨道，回放其一个周期的 3D 点。
"""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

from app.services import ode_solver

# 暂态丢弃比例：前 30% 视为趋近吸引子的暂态
_TRANSIENT_FRAC = 0.3
# 聚类半径相对截面尺度的比例
_CLUSTER_FRAC = 0.02
# 闭合误差相对截面尺度的比例（判定周期是否成立）
_CLOSURE_FRAC = 0.03
# 探测的最大周期
_MAX_PERIOD = 6


def _section_crossings(
    times: NDArray[np.float64],
    points: NDArray[np.float64],
) -> tuple[NDArray[np.float64], NDArray[np.intp]]:
    """收集庞加莱截面的向上穿越点，返回 (交点[M,3], 原始索引[M])。

    自适应选取截面坐标：在 x/y/z 三个「该坐标 = 其均值」的候选平面中，
    取向上穿越次数最多者（最具振荡性，如 Rössler 在 x-y 平面螺旋，
    洛伦兹在 z 方向双叶）。线性插值定位精确交点。
    """
    best: tuple[NDArray[np.float64], NDArray[np.intp]] | None = None
    best_count = -1
    for axis in range(3):
        coord = points[:, axis]
        shifted = coord - float(np.mean(coord))

        cross_pts: list[NDArray[np.float64]] = []
        cross_idx: list[int] = []
        for i in range(len(shifted) - 1):
            if shifted[i] < 0.0 <= shifted[i + 1]:
                denom = shifted[i + 1] - shifted[i]
                frac = -shifted[i] / denom if denom != 0.0 else 0.0
                cross_pts.append(points[i] + frac * (points[i + 1] - points[i]))
                cross_idx.append(i)

        if len(cross_pts) > best_count:
            best_count = len(cross_pts)
            if cross_pts:
                best = (np.asarray(cross_pts), np.asarray(cross_idx, dtype=np.intp))

    if best is None:
        return np.empty((0, 3)), np.empty((0,), dtype=np.intp)
    return best


def _scene_scale(points: NDArray[np.float64]) -> float:
    """吸引子的空间尺度：各坐标极差的最大值。"""
    span = points.max(axis=0) - points.min(axis=0)
    return float(np.max(span)) or 1.0


def _cluster_labels(section_pts: NDArray[np.float64], radius: float) -> NDArray[np.intp]:
    """单遍贪心聚类，返回每个截面点的聚类标签。"""
    labels = np.full(len(section_pts), -1, dtype=np.intp)
    centers: list[NDArray[np.float64]] = []
    for i, pt in enumerate(section_pts):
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


def find_periodic_orbits(
    system: str,
    params: dict[str, float] | None,
    initial: list[float] | None = None,
    steps: int = 8000,
    dt: float = 0.01,
) -> list[dict[str, object]]:
    """探测低周期轨道。

    Returns:
        列表，每项 {"period": int, "points": [[x,y,z],...]}，
        points 为该周期轨道一个周期的 3D 采样点；按周期升序、去重。
    """
    times, points = ode_solver.integrate(system, params, initial, steps, dt)

    start = int(len(points) * _TRANSIENT_FRAC)
    times, points = times[start:], points[start:]

    section_pts, section_idx = _section_crossings(times, points)
    if len(section_pts) < 4:
        return []

    scale = _scene_scale(points)
    radius = scale * _CLUSTER_FRAC
    closure_tol = scale * _CLOSURE_FRAC

    labels = _cluster_labels(section_pts, radius)

    orbits: list[dict[str, object]] = []
    seen_periods: set[int] = set()

    # 对每个候选周期 p，检查「间隔 p 个穿越后回到同一聚类」的占比与闭合误差
    for p in range(1, _MAX_PERIOD + 1):
        if len(section_pts) <= p:
            break
        deltas = np.linalg.norm(section_pts[p:] - section_pts[:-p], axis=1)
        same_cluster = labels[p:] == labels[:-p]
        # 闭合：回归映射 p 步后位移小于容差
        closed = deltas < closure_tol
        match = same_cluster & closed
        if match.mean() < 0.4:  # 不足 40% 的点满足，判定非该周期
            continue

        # 找到第一个满足闭合的位置，回放其一个周期的 3D 轨迹
        first = int(np.argmax(match))
        i0 = int(section_idx[first])
        i1 = int(section_idx[first + p])
        orbit_pts = points[i0 : i1 + 1]
        if len(orbit_pts) < 2:
            continue

        # 真正的「基本周期」：避免把周期 1 重复报成 2、3
        base_period = _reduce_period(p, seen_periods)
        if base_period in seen_periods:
            continue
        seen_periods.add(base_period)
        orbits.append({"period": base_period, "points": orbit_pts.tolist()})

    return orbits


def _reduce_period(p: int, seen: set[int]) -> int:
    """若 p 是某个已识别更小周期的整数倍，则归并到该基本周期。"""
    for q in sorted(seen):
        if q > 0 and p % q == 0:
            return q
    return p
