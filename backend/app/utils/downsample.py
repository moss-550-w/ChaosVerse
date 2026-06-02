"""轨迹点降采样：限制返回前端的点数，保证渲染性能（≤5000 点）。"""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray


def downsample(
    times: NDArray[np.float64],
    points: NDArray[np.float64],
    max_points: int = 5000,
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """均匀抽稀，保证首尾点保留。

    Args:
        times: 时间序列 [N]。
        points: 轨迹点 [N, 3]。
        max_points: 返回上限。

    Returns:
        抽稀后的 (times, points)，长度 ≤ max_points。
    """
    n = len(points)
    if n <= max_points:
        return times, points

    # 均匀取 max_points 个索引，linspace 含首尾且去重
    idx = np.unique(np.linspace(0, n - 1, max_points).astype(np.int64))
    return times[idx], points[idx]
