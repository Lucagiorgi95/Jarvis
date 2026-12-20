"""Skill `calc` (L0): aritmetica sicura con l'AST, mai `eval` (FR-TOOL-005).

Il 9B sbaglia i conti (ADR-007): per i calcoli non banali li fa questa skill.
"""

from __future__ import annotations

import ast
import math
import operator
import re
from collections.abc import Callable
from typing import Any

from jarvis.core.config import JarvisConfig
from jarvis.core.contracts import PermissionLevel, ToolContext, ToolResult, ToolSpec
from jarvis.skills.registry import SkillDeps

_BIN: dict[type[ast.operator], Callable[[Any, Any], Any]] = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}  # fmt: skip
_FUNCS: dict[str, Callable[[float], float]] = {"sqrt": math.sqrt, "abs": abs, "round": round}
_WORDS = (
    (r"(\d)\s*%\s*di\s*", r"\1/100*"), (r"\bradice(?: quadrata)?(?: di)?\s*", "sqrt "),
    (r"\bper\b|[x×]", "*"), (r"\bdiviso(?: per)?\b|÷|:", "/"), (r"\bpiù\b", "+"),
    (r"\bmeno\b", "-"), (r"\^", "**"), (r"(\d)\.(\d{3})\b", r"\1\2"), (r"(\d),(\d)", r"\1.\2"),
)  # fmt: skip
MAX_ABS = 1e15


class CalcError(ValueError):
    pass


def evaluate(expression: str) -> float:
    """Valuta `expression` (anche "20% di 150", "3 per 4", "radice di 2"); ValueError se no."""
    text = expression.lower().strip()
    for pattern, repl in _WORDS:
        text = re.sub(pattern, repl, text)
    text = re.sub(r"sqrt\s+([\d.]+)", r"sqrt(\1)", text)
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError as exc:
        raise CalcError("espressione non valida") from exc
    value = _eval(tree.body)
    if not math.isfinite(value) or abs(value) > MAX_ABS:
        raise CalcError("risultato troppo grande")
    return value


def _eval(node: ast.expr) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, int | float):
        if isinstance(node.value, bool):
            raise CalcError("espressione non valida")
        return float(node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub | ast.UAdd):
        value = _eval(node.operand)
        return -value if isinstance(node.op, ast.USub) else value
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN:
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow) and (abs(right) > 100 or abs(left) > 1e6):
            raise CalcError("potenza troppo grande")
        try:
            return float(_BIN[type(node.op)](left, right))
        except ZeroDivisionError as exc:
            raise CalcError("divisione per zero") from exc
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and len(node.args) == 1:
        func = _FUNCS.get(node.func.id)
        if func is not None and not node.keywords:
            try:
                return float(func(_eval(node.args[0])))
            except ValueError as exc:
                raise CalcError("operazione non definita") from exc
    raise CalcError("espressione non valida")


def format_number(value: float) -> str:
    """Formato italiano: virgola decimale, al massimo 6 decimali, niente zeri finali."""
    if value == int(value):
        return str(int(value))
    return f"{value:.6f}".rstrip("0").rstrip(".").replace(".", ",")


class CalcSkill:
    name = "calc"

    def tools(self) -> list[ToolSpec]:
        return [
            ToolSpec(
                name="calculate",
                description=(
                    "Calcola quanto fa un'espressione aritmetica: somma, sottrai, moltiplica, "
                    "dividi, sottrazioni, percentuali (per cento), potenze, radice quadrata."
                ),
                parameters={
                    "type": "object",
                    "properties": {"expression": {"type": "string", "description": "es. 12*4"}},
                    "required": ["expression"],
                },
                level=PermissionLevel.L0,
            )
        ]

    async def execute(self, tool: str, args: dict[str, Any], ctx: ToolContext) -> ToolResult:
        try:
            value = evaluate(str(args["expression"]))
        except CalcError as exc:
            return ToolResult(ok=False, content="", error=str(exc))
        return ToolResult(ok=True, content=format_number(value), data={"value": value})


def create(cfg: JarvisConfig, deps: SkillDeps) -> CalcSkill:
    return CalcSkill()
