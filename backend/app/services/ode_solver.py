"""混沌吸引子数值积分服务。

封装洛伦兹 / 陈氏 / 若斯叻 等耗散系统的 ODE 求解，统一使用
`scipy.integrate.solve_ivp` 的 RK45 方法，并设 `max_step` 防止混沌区数值溢出。
服务层保持无状态、纯函数风格，便于单测与后期接入缓存 / Celery。
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
from numpy.typing import NDArray
from scipy.integrate import solve_ivp

# RHS 函数签名：f(state, params) -> [dx, dy, dz]
RHS = Callable[[NDArray[np.float64], dict[str, float]], list[float]]


def _lorenz(s: NDArray[np.float64], p: dict[str, float]) -> list[float]:
    x, y, z = s
    sigma, rho, beta = p["sigma"], p["rho"], p["beta"]
    return [sigma * (y - x), x * (rho - z) - y, x * y - beta * z]


def _chen(s: NDArray[np.float64], p: dict[str, float]) -> list[float]:
    x, y, z = s
    a, b, c = p["a"], p["b"], p["c"]
    return [a * (y - x), (c - a) * x - x * z + c * y, x * y - b * z]


def _rossler(s: NDArray[np.float64], p: dict[str, float]) -> list[float]:
    x, y, z = s
    a, b, c = p["a"], p["b"], p["c"]
    return [-y - z, x + a * y, b + z * (x - c)]


class SystemSpec:
    """单个动力系统的规格：RHS、默认参数、默认初值。"""

    def __init__(
        self,
        rhs: RHS,
        default_params: dict[str, float],
        default_initial: tuple[float, float, float],
    ) -> None:
        self.rhs = rhs
        self.default_params = default_params
        self.default_initial = default_initial


# 系统注册表：新增系统只需在此登记
SYSTEMS: dict[str, SystemSpec] = {
    "lorenz": SystemSpec(
        _lorenz,
        {"sigma": 10.0, "rho": 28.0, "beta": 8.0 / 3.0},
        (1.0, 1.0, 1.0),
    ),
    "chen": SystemSpec(
        _chen,
        {"a": 35.0, "b": 3.0, "c": 28.0},
        (-0.1, 0.5, -0.6),
    ),
    "rossler": SystemSpec(
        _rossler,
        {"a": 0.2, "b": 0.2, "c": 5.7},
        (0.0, 1.0, 0.0),
    ),
}

# 数值发散阈值：任一坐标绝对值超过即判定发散
_DIVERGENCE_LIMIT = 1.0e6


class DivergenceError(ValueError):
    """系统数值发散（参数不合理导致解爆炸）。"""


def get_defaults(system: str) -> dict[str, object]:
    """返回指定系统的默认参数与初值，供前端初始化使用。"""
    spec = _require_spec(system)
    return {
        "params": dict(spec.default_params),
        "initial": list(spec.default_initial),
    }


def _require_spec(system: str) -> SystemSpec:
    spec = SYSTEMS.get(system)
    if spec is None:
        raise KeyError(f"未知系统类型: {system}")
    return spec


def _merge_params(spec: SystemSpec, params: dict[str, float] | None) -> dict[str, float]:
    """用用户参数覆盖默认参数；忽略未知键。"""
    merged = dict(spec.default_params)
    if params:
        for key, value in params.items():
            if key in merged:
                merged[key] = float(value)
    return merged


def integrate(
    system: str,
    params: dict[str, float] | None,
    initial: list[float] | None,
    steps: int,
    dt: float,
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """积分给定系统，返回 (times[N], points[N,3])。

    Args:
        system: 系统类型键（lorenz/chen/rossler）。
        params: 覆盖默认值的参数字典，None 取默认。
        initial: 初值 [x,y,z]，None 取默认。
        steps: 采样点数（含起点）。
        dt: 采样时间步长，总时长 = steps * dt。

    Raises:
        DivergenceError: 解发散。
        KeyError: 未知系统。
    """
    spec = _require_spec(system)
    p = _merge_params(spec, params)
    y0 = np.asarray(initial if initial is not None else spec.default_initial, dtype=np.float64)

    t_end = steps * dt
    t_eval = np.linspace(0.0, t_end, steps)

    sol = solve_ivp(
        fun=lambda _t, s: spec.rhs(s, p),
        t_span=(0.0, t_end),
        y0=y0,
        method="RK45",
        t_eval=t_eval,
        max_step=dt,
        rtol=1e-7,
        atol=1e-9,
    )

    points = sol.y.T  # 形状 [N, 3]
    if not np.all(np.isfinite(points)) or np.max(np.abs(points)) > _DIVERGENCE_LIMIT:
        raise DivergenceError("系统发散")

    return sol.t, points


def perturb(
    system: str,
    params: dict[str, float] | None,
    initial: list[float] | None,
    steps: int,
    dt: float,
    inject_step: int,
    delta: float,
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """在基轨迹的 inject_step 处注入扰动，返回分叉支线 (times, points)。

    支线时间戳为全局时间（从注入时刻起算），便于与基轨迹对齐绘制。
    扰动沿 x 方向施加，模长为 delta。无服务端状态，纯重算。
    """
    # 先得到基轨迹以取注入点状态
    base_times, base_points = integrate(system, params, initial, steps, dt)

    idx = int(np.clip(inject_step, 0, len(base_points) - 1))
    inject_state = base_points[idx].copy()
    inject_state[0] += delta  # 沿 x 注入微扰
    t0 = float(base_times[idx])

    remaining = len(base_points) - idx
    if remaining < 2:
        # 注入点在末尾，无可生长区间，返回单点
        return np.array([t0]), inject_state.reshape(1, 3)

    spec = _require_spec(system)
    p = _merge_params(spec, params)
    t_end = (remaining - 1) * dt
    t_eval = np.linspace(0.0, t_end, remaining)

    sol = solve_ivp(
        fun=lambda _t, s: spec.rhs(s, p),
        t_span=(0.0, t_end),
        y0=inject_state,
        method="RK45",
        t_eval=t_eval,
        max_step=dt,
        rtol=1e-7,
        atol=1e-9,
    )

    points = sol.y.T
    if not np.all(np.isfinite(points)) or np.max(np.abs(points)) > _DIVERGENCE_LIMIT:
        raise DivergenceError("系统发散")

    return sol.t + t0, points  # 平移到全局时间
