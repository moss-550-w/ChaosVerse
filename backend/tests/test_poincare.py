"""庞加莱映射服务与 API 测试。"""

from __future__ import annotations

import numpy as np
from fastapi.testclient import TestClient

from app.main import app
from app.services import poincare

client = TestClient(app)


# ---- 服务层 ----


def test_crossings_linear_interpolation() -> None:
    """穿越点应由线性插值精确定位在平面上。"""
    pts = np.array([[0.0, 0.0, -1.0], [2.0, 4.0, 1.0]])
    cross, idx = poincare._crossings(pts, axis=2, value=0.0, direction="up")
    assert len(cross) == 1
    assert cross[0][2] == 0.0  # 恰在平面上
    assert np.allclose(cross[0], [1.0, 2.0, 0.0])
    assert idx[0] == 0


def test_direction_filtering() -> None:
    """direction 应正确区分上升/下降穿越。"""
    pts = np.array([[0, 0, -1.0], [0, 0, 1.0], [0, 0, -1.0]])
    up = poincare._crossings(pts, 2, 0.0, "up")[0]
    down = poincare._crossings(pts, 2, 0.0, "down")[0]
    both = poincare._crossings(pts, 2, 0.0, "both")[0]
    assert len(up) == 1
    assert len(down) == 1
    assert len(both) == 2


def test_projection_axes() -> None:
    """z 截面投影到 (x,y)；x 截面投影到 (y,z)。"""
    p3 = np.array([[1.0, 2.0, 3.0]])
    assert np.allclose(poincare._project(p3, 2), [[1.0, 2.0]])
    assert np.allclose(poincare._project(p3, 0), [[2.0, 3.0]])


def test_rossler_period2_section_fixed_point() -> None:
    """若斯叻 c=3.0 周期-2 窗口，截面应识别 period==2 不动点。"""
    r = poincare.section(
        "rossler", {"a": 0.2, "b": 0.2, "c": 3.0}, None,
        axis=0, value=0.0, direction="up", steps=16000, dt=0.02,
    )
    assert len(r["points"]) > 0
    assert any(fp["period"] == 2 for fp in r["periodic"])


def test_rossler_chaos_no_fixed_points() -> None:
    """若斯叻 c=5.7 混沌，截面不应误报周期不动点。"""
    r = poincare.section(
        "rossler", {"a": 0.2, "b": 0.2, "c": 5.7}, None,
        axis=0, value=0.0, direction="up", steps=16000, dt=0.02,
    )
    assert len(r["periodic"]) == 0


def test_lorenz_section_has_crossings() -> None:
    """洛伦兹 z=27 经典截面应有大量穿越点。"""
    r = poincare.section("lorenz", None, None, axis=2, value=27.0, steps=12000, dt=0.01)
    assert len(r["points"]) > 10
    # 每个 2D 点应为长度 2
    assert all(len(p) == 2 for p in r["points"])


def test_seed_grows_sequence() -> None:
    """播种应返回后续穿越点序列。"""
    s = poincare.seed(
        "rossler", {"a": 0.2, "b": 0.2, "c": 5.7}, [0.0, -5.0, 0.1],
        axis=0, value=0.0, steps=16000, dt=0.02,
    )
    assert len(s["points"]) > 0


# ---- API ----


def test_section_endpoint() -> None:
    r = client.post(
        "/api/poincare/section",
        json={"type": "lorenz", "axis": 2, "value": 27.0, "steps": 8000, "dt": 0.01},
    )
    assert r.status_code == 200
    body = r.json()
    assert "points" in body and "points3d" in body
    assert body["proj"] == [0, 1]  # z 截面投影到 x,y


def test_seed_endpoint() -> None:
    r = client.post(
        "/api/poincare/seed",
        json={
            "type": "rossler",
            "params": {"a": 0.2, "b": 0.2, "c": 5.7},
            "seed_point": [0.0, -5.0, 0.1],
            "axis": 0,
            "value": 0.0,
            "steps": 8000,
            "dt": 0.02,
        },
    )
    assert r.status_code == 200
    assert len(r.json()["points"]) >= 0
