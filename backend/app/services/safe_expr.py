"""自定义映射表达式安全沙箱（design.md 3.4 + CLAUDE.md 安全沙箱硬约束）。

用户可输入形如 `r * x * (1 - x)` 的一维映射表达式，后端需安全求值。
**绝不使用裸 eval**：改为解析 AST 并对节点类型做白名单校验，
仅允许：数字常量、变量 x/r、算术与幂运算、一元正负、括号，
以及一组白名单数学函数（sin/cos/exp/...）。

任何包含属性访问、下标、import、赋值、推导式、lambda、双下划线、
未知名称或未知函数调用的表达式一律拒绝（抛 UnsafeExpressionError）。
编译后的表达式以向量化方式作用于 NumPy 数组，支持批量迭代。
"""

from __future__ import annotations

import ast
import math
from collections.abc import Callable

import numpy as np
from numpy.typing import NDArray


class UnsafeExpressionError(ValueError):
    """表达式包含不被允许的语法 / 名称。"""


# 允许的变量名
_ALLOWED_NAMES = frozenset({"x", "r"})

# 允许的数学函数（向量化版本，作用于 ndarray）
_ALLOWED_FUNCS: dict[str, Callable[..., object]] = {
    "sin": np.sin,
    "cos": np.cos,
    "tan": np.tan,
    "exp": np.exp,
    "log": np.log,
    "sqrt": np.sqrt,
    "abs": np.abs,
    "pow": np.power,
    "sinh": np.sinh,
    "cosh": np.cosh,
    "tanh": np.tanh,
}

# 允许的常量
_ALLOWED_CONSTS: dict[str, float] = {
    "pi": math.pi,
    "e": math.e,
}

# 允许的 AST 节点类型白名单
_ALLOWED_NODES = (
    ast.Expression,
    ast.BinOp,
    ast.UnaryOp,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.Div,
    ast.Pow,
    ast.Mod,
    ast.USub,
    ast.UAdd,
    ast.Call,
    ast.Name,
    ast.Load,
    ast.Constant,
)


def _validate(node: ast.AST) -> None:
    """递归校验 AST：节点类型、名称、函数调用均须在白名单内。"""
    if not isinstance(node, _ALLOWED_NODES):
        raise UnsafeExpressionError(f"不允许的语法节点: {type(node).__name__}")

    if isinstance(node, ast.Constant):
        if not isinstance(node.value, (int, float)):
            raise UnsafeExpressionError("仅允许数字常量")

    elif isinstance(node, ast.Name):
        if node.id not in _ALLOWED_NAMES and node.id not in _ALLOWED_CONSTS:
            raise UnsafeExpressionError(f"未知名称: {node.id}")
        # 双下划线名称一律拒绝（防御性）
        if node.id.startswith("__"):
            raise UnsafeExpressionError("禁止双下划线名称")

    elif isinstance(node, ast.Call):
        # 仅允许「直接函数名调用」，禁止属性 / 任意可调用
        if not isinstance(node.func, ast.Name):
            raise UnsafeExpressionError("仅允许调用白名单函数")
        if node.func.id not in _ALLOWED_FUNCS:
            raise UnsafeExpressionError(f"未知函数: {node.func.id}")
        if node.keywords:
            raise UnsafeExpressionError("函数不支持关键字参数")
        # 仅递归校验实参，func 名本身已在上面单独校验（不当作变量名）
        for arg in node.args:
            _validate(arg)
        return

    for child in ast.iter_child_nodes(node):
        _validate(child)


def compile_map(expression: str) -> Callable[[NDArray[np.float64], float], NDArray[np.float64]]:
    """把用户表达式编译为安全的映射函数 f(x, r) -> x_next。

    x 为 NumPy 数组（支持批量轨道），r 为标量参数。
    校验通过后用受限命名空间 eval 已编译的代码对象（无 builtins）。

    Raises:
        UnsafeExpressionError: 表达式不安全或语法错误。
    """
    if len(expression) > 200:
        raise UnsafeExpressionError("表达式过长")
    if "__" in expression:
        raise UnsafeExpressionError("禁止双下划线")

    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise UnsafeExpressionError(f"语法错误: {exc.msg}") from None

    _validate(tree)
    code = compile(tree, "<custom-map>", "eval")

    # 受限命名空间：禁用所有内建，仅暴露白名单函数 / 常量
    safe_globals: dict[str, object] = {"__builtins__": {}}
    safe_globals.update(_ALLOWED_FUNCS)
    safe_globals.update(_ALLOWED_CONSTS)

    def fn(x: NDArray[np.float64], r: float) -> NDArray[np.float64]:
        local = {"x": x, "r": r}
        result = eval(code, safe_globals, local)  # noqa: S307 — 已通过 AST 白名单校验
        return np.asarray(result, dtype=np.float64)

    return fn
