"""Check bounded mathematical expressions without executing input code."""
from __future__ import annotations

import ast
import math
import sympy as sp
from pydantic import BaseModel, ConfigDict, Field


class EqualityCheck(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lhs: str = Field(min_length=1, max_length=250)
    rhs: str = Field(min_length=1, max_length=250)
    purpose: str = Field(min_length=1, max_length=200)
    final: bool = False


def expression(text):
    if not isinstance(text, str) or not 1 <= len(text) <= 250:
        raise ValueError("Math expressions must contain 1–250 characters.")
    try:
        tree = ast.parse(text.strip().replace("^", "**"), mode="eval")
    except SyntaxError as error:
        raise ValueError("Unsupported mathematical expression.") from error
    if len(list(ast.walk(tree))) > 80:
        raise ValueError("Mathematical expression is too large.")
    functions = {"sqrt": sp.sqrt, "sin": sp.sin, "cos": sp.cos, "tan": sp.tan}

    def read(node, depth=0):
        if depth > 12:
            raise ValueError("Mathematical expression is too deep.")
        if isinstance(node, ast.Constant) and type(node.value) in {int, float}:
            if not math.isfinite(node.value) or abs(node.value) > 1_000_000:
                raise ValueError("Number is out of bounds.")
            return sp.Rational(str(node.value))
        if isinstance(node, ast.Name) and node.id in {"x", "y", "h", "pi"}:
            return sp.pi if node.id == "pi" else sp.Symbol(node.id, real=True)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = read(node.operand, depth + 1)
            return value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.BinOp):
            left, right = read(node.left, depth + 1), read(node.right, depth + 1)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div) and right != 0:
                return left / right
            if isinstance(node.op, ast.Pow) and right.is_number and abs(right) <= 8:
                if sp.count_ops(left) > 12 or (left.is_number and abs(left) > 10**12):
                    raise ValueError("Power base is too large.")
                return left ** right
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id in functions and len(node.args) == 1 and not node.keywords):
            return functions[node.func.id](read(node.args[0], depth + 1))
        raise ValueError("Only bounded arithmetic, x/y/h/pi and sqrt/sin/cos/tan are supported.")

    result = read(tree.body)
    if result.has(sp.zoo, sp.oo, -sp.oo, sp.nan, sp.I):
        raise ValueError("Expression must be finite and real.")
    return result


def verify(checks, answer=None):
    receipts = []
    final_checks = []
    for check in checks:
        check = EqualityCheck.model_validate(check)
        if sp.simplify(expression(check.lhs) - expression(check.rhs)) != 0:
            raise ValueError(f"Mathematical check failed: {check.purpose}")
        receipts.append({**check.model_dump(), "status": "passed"})
        if check.final:
            final_checks.append(check)
    if answer is not None:
        if not final_checks or not any(
                sp.simplify(expression(answer) - expression(check.rhs)) == 0
                for check in final_checks):
            raise ValueError("Final answer is not linked to a passed mathematical check.")
    return receipts
