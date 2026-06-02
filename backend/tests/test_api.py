"""FastAPI API 端到端测试。"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def test_health_check(client: TestClient) -> None:
    """测试健康检查端点。"""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"


def test_list_systems(client: TestClient) -> None:
    """测试列出可用系统端点。"""
    response = client.get("/api/attractor/systems")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 3
    system_names = [sys["type"] for sys in data]
    assert "lorenz" in system_names
    assert "chen" in system_names
    assert "rossler" in system_names


def test_compute_trajectory(client: TestClient) -> None:
    """测试计算轨迹端点。"""
    payload = {
        "type": "lorenz",
        "params": None,
        "initial": None,
        "steps": 1000,
        "dt": 0.01,
    }
    response = client.post("/api/attractor/trajectory", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "id" in data
    assert data["type"] == "lorenz"
    assert isinstance(data["points"], list)
    assert isinstance(data["times"], list)
    assert len(data["points"]) > 0
    assert len(data["times"]) > 0


def test_compute_perturb(client: TestClient) -> None:
    """测试扰动分叉端点。"""
    payload = {
        "type": "lorenz",
        "params": None,
        "initial": None,
        "steps": 1000,
        "dt": 0.01,
        "inject_step": 300,
        "delta": 1e-6,
    }
    response = client.post("/api/attractor/perturb", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "id" in data
    assert data["type"] == "lorenz"
    assert isinstance(data["points"], list)
    assert isinstance(data["times"], list)
    assert "inject_step" in data


def test_unknown_system_returns_422(client: TestClient) -> None:
    """测试未知系统返回 422。"""
    payload = {
        "type": "unknown",
        "params": None,
        "initial": None,
        "steps": 100,
        "dt": 0.01,
    }
    response = client.post("/api/attractor/trajectory", json=payload)
    assert response.status_code == 422


def test_divergent_params_returns_422(client: TestClient) -> None:
    """测试发散参数返回 422。"""
    payload = {
        "type": "rossler",
        "params": {"a": 50.0, "b": 100000.0, "c": 0.1},
        "initial": [1.0, 1.0, 1.0],
        "steps": 2000,
        "dt": 0.5,
    }
    response = client.post("/api/attractor/trajectory", json=payload)
    assert response.status_code == 422
