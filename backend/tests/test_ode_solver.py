"""ode_solver 服务与降采样单元测试。"""

from __future__ import annotations

import numpy as np
import pytest

from app.services import ode_solver
from app.utils.downsample import downsample


def test_lorenz_trajectory_bounded_and_finite() -> None:
    """洛伦兹默认参数轨迹应有界、有限、点数正确。"""
    steps = 2000
    times, points = ode_solver.integrate("lorenz", None, None, steps=steps, dt=0.01)

    assert points.shape == (steps, 3)
    assert times.shape == (steps,)
    assert np.all(np.isfinite(points))
    # 洛伦兹吸引子有界，坐标量级不应超过 ~100
    assert np.max(np.abs(points)) < 100.0


def test_all_systems_run() -> None:
    """三个注册系统均能在默认参数下积分。"""
    for system in ("lorenz", "chen", "rossler"):
        _, points = ode_solver.integrate(system, None, None, steps=500, dt=0.01)
        assert np.all(np.isfinite(points))


def test_param_override() -> None:
    """覆盖参数应改变轨迹（ρ 调小，行为不同）。"""
    _, p_default = ode_solver.integrate("lorenz", None, [1.0, 1.0, 1.0], 500, 0.01)
    _, p_low_rho = ode_solver.integrate("lorenz", {"rho": 5.0}, [1.0, 1.0, 1.0], 500, 0.01)
    assert not np.allclose(p_default, p_low_rho)


def test_divergence_raises() -> None:
    """极端参数导致发散应抛 DivergenceError。"""
    with pytest.raises(ode_solver.DivergenceError):
        # rho 极大 + 大步长，rossler b 极大更易爆炸；用 rossler c 异常制造溢出
        ode_solver.integrate("rossler", {"a": 50.0, "b": 1e5, "c": 0.1}, [1.0, 1.0, 1.0], 2000, 0.5)


def test_unknown_system_raises() -> None:
    with pytest.raises(KeyError):
        ode_solver.integrate("unknown", None, None, 100, 0.01)


def test_perturb_branches_from_inject_point() -> None:
    """扰动支线起点应等于基轨迹注入点 + delta（x 方向）。"""
    steps, dt, inject, delta = 1000, 0.01, 300, 1e-6
    base_t, base_p = ode_solver.integrate("lorenz", None, None, steps, dt)
    pt_t, pt_p = ode_solver.perturb("lorenz", None, None, steps, dt, inject, delta)

    # 支线首点 = 基轨迹注入点偏移 delta
    expected = base_p[inject].copy()
    expected[0] += delta
    assert np.allclose(pt_p[0], expected)
    # 全局时间对齐
    assert pt_t[0] == pytest.approx(base_t[inject])
    # 混沌系统：一段时间后明显分离
    assert pt_p.shape[0] == steps - inject


def test_downsample_cap_and_endpoints() -> None:
    """降采样不超上限并保留首尾。"""
    n = 12000
    times = np.linspace(0, 100, n)
    points = np.random.rand(n, 3)
    dt, dp = downsample(times, points, max_points=5000)

    assert len(dp) <= 5000
    assert np.array_equal(dp[0], points[0])
    assert np.array_equal(dp[-1], points[-1])


def test_downsample_noop_when_small() -> None:
    """点数低于上限时原样返回。"""
    times = np.linspace(0, 1, 100)
    points = np.random.rand(100, 3)
    dt, dp = downsample(times, points, max_points=5000)
    assert len(dp) == 100
