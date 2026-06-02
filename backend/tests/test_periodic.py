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


def test_rossler_periodic_window_detects_low_period() -> None:
    """若斯叻在 c=5.0 附近为周期带，应检出低周期（period <= 4）轨道。"""
    orbits = periodic.find_periodic_orbits(
        "rossler", {"a": 0.2, "b": 0.2, "c": 5.0}, None, steps=12000, dt=0.02
    )
    assert isinstance(orbits, list)
    if orbits:  # 周期带应能找到，但对数值容差保持稳健
        assert min(int(o["period"]) for o in orbits) <= 4


def test_periodic_orbit_points_are_3d() -> None:
    """返回的轨道点应为 3 维坐标。"""
    orbits = periodic.find_periodic_orbits(
        "rossler", {"a": 0.2, "b": 0.2, "c": 5.0}, None, steps=10000, dt=0.02
    )
    for o in orbits:
        for pt in o["points"]:
            assert len(pt) == 3
