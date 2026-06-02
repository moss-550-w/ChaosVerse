"""分形服务与 API 单元/端到端测试。"""

from __future__ import annotations

import struct
import tempfile

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import fractal
from app.utils.png import encode_png

client = TestClient(app)


# ---- 服务层：逃逸迭代正确性 ----


def test_mandelbrot_inside_point_does_not_escape() -> None:
    """主心形内 c=-0.5 应收敛（周期 1），c=0 不逃逸。"""
    assert fractal.iteration_sequence("mandelbrot", -0.5, 0.0, 200)["escaped"] is False
    r0 = fractal.iteration_sequence("mandelbrot", 0.0, 0.0, 100)
    assert r0["escaped"] is False
    assert r0["period"] == 1


def test_mandelbrot_outside_point_escapes_fast() -> None:
    """远离集合的 c=(2,2) 应迅速逃逸。"""
    r = fractal.iteration_sequence("mandelbrot", 2.0, 2.0, 100)
    assert r["escaped"] is True
    assert r["escape_step"] is not None and r["escape_step"] <= 3


def test_render_region_shape_and_dtype() -> None:
    """渲染输出为 [H,W,3] uint8，且像素值落在 0-255。"""
    img = fractal.render_region("mandelbrot", -2.0, 1.0, -1.5, 1.5, 64, 48, 100)
    assert img.shape == (48, 64, 3)
    assert img.dtype == np.uint8
    assert img.min() >= 0 and img.max() <= 255


def test_julia_renders() -> None:
    """朱利亚集渲染应得到非全黑图像（存在逃逸点着色）。"""
    img = fractal.render_region("julia", -2.0, 2.0, -2.0, 2.0, 64, 64, 120, c_real=-0.8, c_imag=0.156)
    assert img.max() > 0


def test_boxcount_dimension_reasonable() -> None:
    """Mandelbrot 区域盒计数维数应在 1~2 的合理范围。"""
    r = fractal.box_count_dimension("mandelbrot", -2.0, 1.0, -1.5, 1.5, 80, resolution=256)
    assert 1.0 <= r["dimension"] <= 2.2
    assert len(r["loglog_data"]) >= 2


# ---- PNG 编码器 ----


def test_encode_png_valid_signature_and_dims() -> None:
    """编码输出应为合法 PNG：签名 + IHDR 尺寸正确。"""
    rgb = np.zeros((10, 20, 3), dtype=np.uint8)
    rgb[..., 0] = 255  # 全红
    png = encode_png(rgb)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert png[12:16] == b"IHDR"
    w, h = struct.unpack(">II", png[16:24])
    assert (w, h) == (20, 10)


def test_encode_png_rejects_non_rgb() -> None:
    with pytest.raises(ValueError):
        encode_png(np.zeros((10, 10), dtype=np.uint8))


# ---- API 端到端 ----


def test_tile_endpoint_returns_png_with_cache_header() -> None:
    """瓦片端点返回 PNG 且声明 immutable 缓存。"""
    params = {
        "type": "mandelbrot",
        "x_min": -2.0, "x_max": 1.0, "y_min": -1.5, "y_max": 1.5,
        "max_iter": 120,
    }
    r = client.get("/api/fractal/tile", params=params)
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/png"
    assert "immutable" in r.headers.get("cache-control", "")
    assert r.content[:8] == b"\x89PNG\r\n\x1a\n"


def test_tile_cache_hit_identical_bytes() -> None:
    """同参数二次请求应命中缓存，返回完全一致的字节。"""
    params = {
        "type": "mandelbrot",
        "x_min": -0.8, "x_max": -0.7, "y_min": 0.1, "y_max": 0.2,
        "max_iter": 200,
    }
    r1 = client.get("/api/fractal/tile", params=params)
    r2 = client.get("/api/fractal/tile", params=params)
    assert r1.content == r2.content


def test_tile_unknown_type_422() -> None:
    r = client.get(
        "/api/fractal/tile",
        params={"type": "foo", "x_min": -2, "x_max": 1, "y_min": -1.5, "y_max": 1.5},
    )
    assert r.status_code == 422


def test_iteration_endpoint() -> None:
    r = client.post(
        "/api/fractal/iteration",
        json={"type": "mandelbrot", "c_real": -0.5, "c_imag": 0.0, "max_iter": 200},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["escaped"] is False
    assert body["period"] == 1
    assert len(body["z"]) >= 2


def test_boxcount_endpoint() -> None:
    r = client.post(
        "/api/fractal/boxcount",
        json={
            "type": "mandelbrot",
            "x_min": -2.0, "x_max": 1.0, "y_min": -1.5, "y_max": 1.5,
            "max_iter": 80, "resolution": 256,
        },
    )
    assert r.status_code == 200
    assert 1.0 <= r.json()["dimension"] <= 2.2
