"""Safe, strategy-agnostic factor formula expressions."""

from __future__ import annotations

import ast
import operator
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from ._factor_pandas import pandas_call

_MAX_SOURCE_LENGTH = 4096
_MAX_AST_NODES = 256
_MAX_AST_DEPTH = 64


@dataclass(frozen=True)
class _Operator:
    arity: int
    window: int | None = None
    grouped: bool = True

    def lookback(self, args: Sequence[ast.AST]) -> int:
        if self.window is None:
            return 0
        return _constant_window(args, self.window)


def _constant_window(args: Sequence[ast.AST], position: int) -> int:
    node = args[position]
    if not isinstance(node, ast.Constant) or isinstance(node.value, bool):
        raise ValueError("window must be a positive integer constant")
    if not isinstance(node.value, int) or not 1 <= node.value <= 1000000:
        raise ValueError("window must be a positive integer constant")
    return node.value


def _default_operators() -> dict[str, _Operator]:
    return {
        **dict.fromkeys(("LOG", "SIGN", "ABS"), _Operator(1, grouped=False)),
        "POWER": _Operator(2, grouped=False),
        "WHERE": _Operator(3, grouped=False),
        **dict.fromkeys(("RANK", "CS_SCALE", "CS_ZSCORE"), _Operator(1)),
        "CS_NEUTRALIZE": _Operator(2),
        **dict.fromkeys(
            (
                "DELAY",
                "RETURNS",
                "STDDEV",
                "TS_MEAN",
                "TS_SUM",
                "TS_MIN",
                "TS_MAX",
                "TS_RANK",
                "TS_SLOPE",
                "TS_RSQUARE",
                "TS_RESI",
                "DECAY_LINEAR",
            ),
            _Operator(2, 1),
        ),
        "TS_QUANTILE": _Operator(3, 1),
        "CORRELATION": _Operator(3, 2),
        "COVARIANCE": _Operator(3, 2),
    }


class OperatorRegistry:
    """Whitelist of formula operators available to :func:`parse_factor`."""

    def __init__(self) -> None:
        self._operators = _default_operators()

    def get(self, name: str) -> _Operator:
        try:
            return self._operators[name]
        except KeyError as exc:
            raise ValueError(f"unknown factor operator: {name}") from exc

    def names(self) -> tuple[str, ...]:
        return tuple(self._operators)


@dataclass(frozen=True)
class FactorExpression:
    """A validated formula that can be interpreted against a DataFrame."""

    _tree: ast.Expression
    _required: tuple[str, ...]
    _lookback: int
    _operators: tuple[str, ...]
    _registry: OperatorRegistry

    def required_columns(self) -> tuple[str, ...]:
        return self._required

    def lookback(self) -> int:
        return self._lookback

    def normalized(self) -> str:
        return ast.unparse(self._tree.body)

    def operators(self) -> tuple[str, ...]:
        return self._operators

    def evaluate(self, frame: pd.DataFrame, *, backend: str = "pandas") -> pd.Series:
        return evaluate_factors(frame, {"factor": self}, backend=backend)["factor"]


def parse_factor(source: str, *, registry: OperatorRegistry | None = None) -> FactorExpression:
    """Parse and validate one safe factor expression."""

    if not isinstance(source, str) or not source.strip():
        raise ValueError("factor expression must be a non-empty string")
    if len(source) > _MAX_SOURCE_LENGTH:
        raise ValueError("factor expression is too large")
    try:
        tree = ast.parse(source, mode="eval")
    except (RecursionError, SyntaxError) as exc:
        raise ValueError("factor expression must contain one expression") from exc
    nodes = list(ast.walk(tree))
    if len(nodes) > _MAX_AST_NODES or _ast_depth(tree) > _MAX_AST_DEPTH:
        raise ValueError("factor expression is too large or deep")

    registry = registry or OperatorRegistry()
    required: list[str] = []
    operators: list[str] = []
    lookback = _validate_node(tree.body, registry, required, operators)
    return FactorExpression(
        tree,
        tuple(required),
        lookback,
        tuple(operators),
        registry,
    )


def _validate_node(  # noqa: C901
    node: ast.AST,
    registry: OperatorRegistry,
    required: list[str],
    operators: list[str],
) -> int:
    if isinstance(node, ast.Name):
        if node.id.startswith("__"):
            raise ValueError("dunder names are not allowed")
        if node.id not in required:
            required.append(node.id)
        return 0
    if (
        isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
        and abs(node.value) <= 1.7976931348623157e308
    ):
        return 0
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        return _validate_node(node.operand, registry, required, operators)
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
        return max(
            _validate_node(node.left, registry, required, operators),
            _validate_node(node.right, registry, required, operators),
        )
    if isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in _OPS:
        return max(
            _validate_node(n, registry, required, operators)
            for n in (node.left, node.comparators[0])
        )
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        if node.keywords or len(node.args) == 0:
            raise ValueError("factor operators do not accept keyword arguments")
        operator = registry.get(node.func.id)
        if len(node.args) != operator.arity:
            raise ValueError(f"{node.func.id} expects {operator.arity} arguments")
        if node.func.id not in operators:
            operators.append(node.func.id)
        child_lookback = max(
            (_validate_node(argument, registry, required, operators) for argument in node.args),
            default=0,
        )
        own_lookback = operator.lookback(node.args)
        if node.func.id == "TS_QUANTILE":
            q = node.args[2]
            if (
                not isinstance(q, ast.Constant)
                or not isinstance(q.value, (int, float))
                or not 0 <= q.value <= 1
            ):
                raise ValueError("quantile must be a constant in [0,1]")
        return child_lookback + own_lookback
    raise ValueError(f"unsupported factor expression syntax: {type(node).__name__}")


def _validate_index(frame: pd.DataFrame) -> None:
    if not isinstance(frame.index, pd.MultiIndex) or not {"symbol", "date"}.issubset(
        frame.index.names
    ):
        raise ValueError("time-series factor operators require a symbol/date MultiIndex")
    index_frame = frame.index.to_frame(index=False)
    if (
        index_frame[["symbol", "date"]].isna().any().any()
        or index_frame.duplicated(["symbol", "date"]).any()
    ):
        raise ValueError("unique non-null symbol/date keys required")
    for _, dates in index_frame.groupby("symbol", sort=False)["date"]:
        if not dates.is_monotonic_increasing:
            raise ValueError("time-series factor input must be sorted by date")


def _ast_depth(node: ast.AST) -> int:
    children = list(ast.iter_child_nodes(node))
    if not children:
        return 1
    return 1 + max(_ast_depth(child) for child in children)


_OPS: dict[type, Any] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Lt: operator.lt,
    ast.Gt: operator.gt,
    ast.LtE: operator.le,
    ast.GtE: operator.ge,
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
}


def _compute(node: ast.AST, visit: Any, call: Any, literal: Any) -> Any:
    if isinstance(node, ast.Constant):
        assert isinstance(node.value, (float, int))
        return literal(float(node.value))
    if isinstance(node, ast.UnaryOp):
        x = visit(node.operand)
        return -x if isinstance(node.op, ast.USub) else x
    if isinstance(node, ast.Compare):
        return _OPS[type(node.ops[0])](visit(node.left), visit(node.comparators[0]))
    if isinstance(node, ast.BinOp):
        return _OPS[type(node.op)](visit(node.left), visit(node.right))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        return call(node.func.id, [visit(a) for a in node.args], node.args)
    raise ValueError("unsupported node")


def evaluate_factors(
    frame: pd.DataFrame, formulas: Mapping[str, str | FactorExpression], *, backend: str = "pandas"
) -> pd.DataFrame:
    """Evaluate shared subexpressions once per panel. Columns are numeric."""
    if not isinstance(frame, pd.DataFrame):
        raise TypeError("frame must be a pandas DataFrame")
    parsed = {k: parse_factor(v) if isinstance(v, str) else v for k, v in formulas.items()}
    if any(f._registry.get(n).grouped for f in parsed.values() for n in f.operators()):
        _validate_index(frame)
    columns = list(dict.fromkeys(c for f in parsed.values() for c in f.required_columns()))
    data = frame[columns].astype("float64").replace([np.inf, -np.inf], np.nan)
    roots = {k: f._tree.body for k, f in parsed.items()}
    if backend == "polars":
        from ._factor_polars import run

        return run(data, roots, _compute)
    if backend != "pandas":
        raise ValueError("unknown factor backend")
    cache: dict[str, Any] = {}

    def visit(node: ast.AST) -> Any:
        if isinstance(node, ast.Name):
            return data[node.id]
        key = ast.dump(node)
        if key not in cache:
            result = _compute(node, visit, pandas_call, lambda v: pd.Series(v, index=frame.index))
            if isinstance(node, ast.Compare):
                result = result.where(visit(node.left).notna() & visit(node.comparators[0]).notna())
            cache[key] = result.astype(float).replace([np.inf, -np.inf], np.nan)
        return cache[key]

    with np.errstate(all="ignore"):
        return pd.DataFrame({k: visit(n) for k, n in roots.items()}, index=frame.index)
