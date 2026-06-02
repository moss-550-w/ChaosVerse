"""分岔扫描、Lyapunov、自定义映射安全沙箱测试。"""

from __future__ import annotations

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import bifurcation as bif
from app.services.safe_expr import UnsafeExpressionError, compile_map

client = TestClient(app)


# ---- 分岔扫描 ----


def test_logistic_period_doubling() -> None:
    """Logistic r=3.2 收敛到周期 2（恰 2 个吸引子值）。"""
    logi = bif.get_preset("logistic")
    x = np.array([0.5])
    for _ in range(600):
        x = logi(x, 3.2)
    sampled = set()
    for _ in range(30):
        x = logi(x, 3.2)
        sampled.add(round(float(x[0]), 3))
    assert len(sampled) == 2


def test_scan_returns_points() -> None:
    logi = bif.get_preset("logistic")
    data = bif.scan(logi, 2.5, 4.0, 400, transient=200, samples=50)
    assert len(data) > 0
    assert all(len(p) == 2 for p in data)


def test_lyapunov_sign_at_known_r() -> None:
    """r=2.8/3.2 稳定(λ<0)，r=3.7/4.0 混沌(λ>0)；r=4.0 ≈ ln2。"""
    logi = bif.get_preset("logistic")
    rs = np.array([2.8, 3.2, 3.7, 4.0])
    lam = bif._lyapunov_1d(logi, rs)
    assert lam[0] < 0 and lam[1] < 0
    assert lam[2] > 0 and lam[3] > 0
    assert lam[3] == pytest.approx(np.log(2), abs=0.05)


def test_heatmap_shape() -> None:
    logi = bif.get_preset("logistic")
    hm = bif.lyapunov_heatmap(logi, 2.5, 4.0, 0.1, 0.9, 40, 30)
    assert len(hm["grid"]) == 30
    assert len(hm["grid"][0]) == 40


# ---- 安全沙箱：正确性 ----


def test_sandbox_logistic_eval() -> None:
    f = compile_map("r * x * (1 - x)")
    assert float(f(np.array([0.5]), 3.2)[0]) == pytest.approx(0.8)


def test_sandbox_allows_whitelisted_funcs() -> None:
    f = compile_map("r * sin(pi * x)")
    assert float(f(np.array([0.5]), 1.0)[0]) == pytest.approx(np.sin(np.pi * 0.5))
    g = compile_map("r * x * exp(-x)")
    assert np.isfinite(float(g(np.array([1.0]), 2.0)[0]))


# ---- 安全沙箱：攻击拦截（关键安全用例）----


@pytest.mark.parametrize(
    "expr",
    [
        "__import__('os').system('x')",
        "x.__class__",
        "().__class__.__bases__",
        "open('/etc/passwd')",
        "eval('1+1')",
        "exec('y=1')",
        "x if r else 0",
        "[i for i in range(10)]",
        "lambda: 1",
        "globals()",
        "x.real",
        "getattr(x, 'foo')",
        "abs(x).bit_length()",
        "r + y",  # 未知变量
        "foo(x)",  # 未知函数
    ],
)
def test_sandbox_blocks_attacks(expr: str) -> None:
    """所有危险 / 越权表达式必须被拒。"""
    with pytest.raises(UnsafeExpressionError):
        compile_map(expr)


def test_sandbox_rejects_dunder_and_long() -> None:
    with pytest.raises(UnsafeExpressionError):
        compile_map("x.__add__(1)")
    with pytest.raises(UnsafeExpressionError):
        compile_map("x" * 300)


# ---- API ----


def test_scan_endpoint() -> None:
    r = client.post("/api/bifurcation/scan", json={"map": "logistic", "steps": 300, "samples": 40})
    assert r.status_code == 200
    body = r.json()
    assert len(body["data"]) > 0
    assert len(body["lyapunov"]) > 0


def test_scan_unknown_map_422() -> None:
    r = client.post("/api/bifurcation/scan", json={"map": "nope"})
    assert r.status_code == 422


def test_custom_endpoint_valid() -> None:
    r = client.post(
        "/api/bifurcation/custom",
        json={"expression": "r * x * (1 - x)", "r_min": 2.5, "r_max": 4.0, "steps": 300},
    )
    assert r.status_code == 200
    assert len(r.json()["data"]) > 0


def test_custom_endpoint_blocks_attack() -> None:
    r = client.post(
        "/api/bifurcation/custom",
        json={"expression": "__import__('os').system('x')"},
    )
    assert r.status_code == 422


def test_heatmap_endpoint() -> None:
    r = client.post(
        "/api/bifurcation/lyapunov_heatmap",
        json={"map": "logistic", "res1": 40, "res2": 30},
    )
    assert r.status_code == 200
    assert r.json()["res1"] == 40
