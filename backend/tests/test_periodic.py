"""周期轨道探测服务单元测试。"""

from __future__ import annotations

from app.services import periodic


def test_periodic_returns_list() -> None:
    """洛伦兹默认参数应能运行并返回列表（允许为空）。"""
    orbits = periodic.find_periodic_orbits("lorenz", None, None, steps=6000, dt=0.01)
    assert isinstance(orbits, list)
    for o in orbits:
        assert "period" in o and "points" in o
        assert isinstance(o["period"], int)
        assert len(o["points"]) >= 2


def test_rossler_period1_window() -> None:
    """若斯叻 c=2.5 为周期-1 窗口，应检出 period==1。"""
    orbits = periodic.find_periodic_orbits(
        "rossler", {"a": 0.2, "b": 0.2, "c": 2.5}, None, steps=16000, dt=0.02
    )
    assert any(int(o["period"]) == 1 for o in orbits)


def test_rossler_period2_window() -> None:
    """若斯叻 c=3.0 为周期-2 窗口，应检出 period==2。"""
    orbits = periodic.find_periodic_orbits(
        "rossler", {"a": 0.2, "b": 0.2, "c": 3.0}, None, steps=16000, dt=0.02
    )
    assert any(int(o["period"]) == 2 for o in orbits)


def test_rossler_chaos_few_orbits() -> None:
    """若斯叻 c=5.7 经典混沌，不应误报低周期轨道。"""
    orbits = periodic.find_periodic_orbits(
        "rossler", {"a": 0.2, "b": 0.2, "c": 5.7}, None, steps=16000, dt=0.02
    )
    assert len(orbits) == 0


def test_periodic_orbit_points_are_3d() -> None:
    """返回的轨道点应为 3 维坐标。"""
    orbits = periodic.find_periodic_orbits(
        "rossler", {"a": 0.2, "b": 0.2, "c": 3.0}, None, steps=16000, dt=0.02
    )
    for o in orbits:
        for pt in o["points"]:
            assert len(pt) == 3
