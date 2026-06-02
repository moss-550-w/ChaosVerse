"""最小 PNG 编码器（仅依赖标准库 zlib/struct）。

后端瓦片返回 PNG 图片流。为避免引入 Pillow/matplotlib 等额外运行时依赖
（当前环境未安装且需联网安装），用标准库实现 RGB→PNG 编码。
PNG 规格简单：签名 + IHDR + IDAT(zlib 压缩的扫描行) + IEND。
"""

from __future__ import annotations

import struct
import zlib

import numpy as np
from numpy.typing import NDArray


def _chunk(tag: bytes, data: bytes) -> bytes:
    """组装一个 PNG chunk：长度 + 类型 + 数据 + CRC32。"""
    return (
        struct.pack(">I", len(data))
        + tag
        + data
        + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    )


def encode_png(rgb: NDArray[np.uint8]) -> bytes:
    """把 [H,W,3] uint8 RGB 数组编码为 PNG 字节流。

    使用 filter type 0（None）逐扫描行，zlib 默认压缩。
    """
    if rgb.ndim != 3 or rgb.shape[2] != 3:
        raise ValueError("encode_png 需要 [H,W,3] 的 RGB 数组")
    rgb = np.ascontiguousarray(rgb, dtype=np.uint8)
    height, width, _ = rgb.shape

    # 每行前置 1 字节 filter 标志（0），再接 RGB 像素
    rows = np.zeros((height, 1 + width * 3), dtype=np.uint8)
    rows[:, 1:] = rgb.reshape(height, width * 3)
    raw = rows.tobytes()

    signature = b"\x89PNG\r\n\x1a\n"
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)  # 8bit, color type 2 = RGB
    idat = zlib.compress(raw, 6)

    return (
        signature
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", idat)
        + _chunk(b"IEND", b"")
    )
