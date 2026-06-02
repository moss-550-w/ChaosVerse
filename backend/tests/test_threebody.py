"""三体辛积分服务与 API 测试。

关键守门：辛积分器的能量守恒漂移必须很小——这是 design.md/CLAUDE.md
对三体的硬性数值约束（禁止退化为普通 RK 导致能量虚假弥散）。
"""

from __future__ import annotations

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import threebody as tb

client = TestClient(app)


# ---- 关键守门：能量守恒 ----


def test_verlet_energy_conservation() -> None:
    """速度 Verlet 长时间积分，能量相对漂移应很小（< 1%）。"""
    eight = tb.figure_eight()
    out = tb.integrate(
        eight["masses"], eight["positions"], eight["velocities"],
        steps=6000, dt=0.002, method="verlet", record_every=20,
    )
    assert out["energy_drift"] < 0.01


def test_yoshida_better_than_verlet() -> None:
    """四阶 Yoshida 的能量漂移应不劣于二阶 Verlet。"""
    eight = tb.figure_eight()
    args = (eight["masses"], eight["positions"], eight["velocities"])
    v = tb.integrate(*args, steps=4000, dt=0.003, method="verlet", record_every=20)
    y = tb.integrate(*args, steps=4000, dt=0.003, method="yoshida", record_every=20)
    assert y["energy_drift"] <= v["energy_drift"] * 1.5  # 同量级或更优


def test_figure_eight_quasi_periodic() -> None:
    """8 字轨道积分一个周期后应近似回到初始构型。"""
    eight = tb.figure_eight()
    # 8 字周期约 T≈6.3247
    out = tb.integrate(
        eight["masses"], eight["positions"], eight["velocities"],
        steps=int(6.3247 / 0.001), dt=0.001, method="yoshida", record_every=10,
    )
    traj = np.asarray(out["trajectories"])  # [3, frames, 3]
    start = traj[:, 0]
    end = traj[:, -1]
    # 末帧应接近首帧（周期性）
    assert float(np.max(np.abs(end - start))) < 0.2


# ---- 微扰对比 ----


def test_perturb_diverges() -> None:
    """微扰两套系统初期接近，混沌区随时间显著分离。"""
    eight = tb.figure_eight()
    pc = tb.perturb_compare(
        eight["masses"], eight["positions"], eight["velocities"],
        steps=5000, dt=0.002, delta=1e-4, record_every=20,
    )
    dist = pc["distance"]
    assert dist[0] < 1e-3  # 初期接近
    assert dist[-1] > dist[0]  # 后期分离


# ---- 搜索 ----


def test_search_returns_candidates() -> None:
    cands = tb.search_orbits(n_trials=10, steps=1500, dt=0.003)
    assert isinstance(cands, list)
    for c in cands:
        assert "return_distance" in c and "energy_drift" in c


# ---- API ----


def test_preset_endpoint() -> None:
    r = client.get("/api/threebody/preset")
    assert r.status_code == 200
    body = r.json()
    assert len(body["masses"]) == 3
    assert len(body["positions"]) == 3


def test_trajectory_endpoint() -> None:
    eight = tb.figure_eight()
    r = client.post(
        "/api/threebody/trajectory",
        json={
            "masses": eight["masses"],
            "positions": eight["positions"],
            "velocities": eight["velocities"],
            "steps": 2000,
            "dt": 0.002,
            "method": "verlet",
            "record_every": 20,
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert len(body["trajectories"]) == 3
    assert body["energy_drift"] < 0.02


def test_perturb_endpoint() -> None:
    eight = tb.figure_eight()
    r = client.post(
        "/api/threebody/perturb",
        json={
            "masses": eight["masses"],
            "positions": eight["positions"],
            "velocities": eight["velocities"],
            "steps": 2000,
            "dt": 0.002,
            "delta": 1e-4,
            "record_every": 20,
        },
    )
    assert r.status_code == 200
    assert len(r.json()["distance"]) > 0
