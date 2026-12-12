"""A small, safe expression evaluator for answers such as ``3x^2 - 2x + 1``.

Supports numbers, one variable, ``+ - * / ^``, parentheses and implicit
multiplication (``2x``, ``(x+2)(x-5)``). It never uses ``eval``.
"""

from __future__ import annotations

import math
import re
from typing import Callable, List, Optional, Tuple

Compiled = Callable[[float], float]

_SUPERSCRIPTS = {
    "⁰": "0",
    "¹": "1",
    "²": "2",
    "³": "3",
    "⁴": "4",
    "⁵": "5",
    "⁶": "6",
    "⁷": "7",
    "⁸": "8",
    "⁹": "9",
}

_Token = Tuple[str, float]  # ("num", value) | ("var", 0) | ("op", ord) | ("(", 0) | (")", 0)


def normalize_expression(text: str) -> str:
    """Unifies superscripts, minus signs, multiplication signs and removes spaces."""
    text = re.sub(
        "[⁰¹²³⁴-⁹]+",
        lambda m: "^" + "".join(_SUPERSCRIPTS[c] for c in m.group(0)),
        text,
    )
    text = re.sub("[−–]", "-", text)
    text = re.sub("[×·]", "*", text)
    text = text.replace("÷", "/")
    return re.sub(r"\s+", "", text)


def _tokenize(text: str, variable: str) -> Optional[List[Tuple[str, object]]]:
    tokens: List[Tuple[str, object]] = []
    i = 0
    var = variable.lower()
    while i < len(text):
        c = text[i]
        if c in "0123456789.":
            j = i
            while j < len(text) and text[j] in "0123456789.":
                j += 1
            try:
                value = float(text[i:j])
            except ValueError:
                return None
            if not math.isfinite(value):
                return None
            tokens.append(("num", value))
            i = j
        elif c.lower() == var:
            tokens.append(("var", None))
            i += 1
        elif c in "+-*/^":
            tokens.append(("op", c))
            i += 1
        elif c in "([":
            tokens.append(("(", None))
            i += 1
        elif c in ")]":
            tokens.append((")", None))
            i += 1
        else:
            return None
    out: List[Tuple[str, object]] = []
    for tok in tokens:
        prev = out[-1] if out else None
        prev_ends = prev is not None and prev[0] in ("num", "var", ")")
        cur_starts = tok[0] in ("num", "var", "(")
        if prev_ends and cur_starts:
            out.append(("op", "*"))
        out.append(tok)
    return out


def _div(a: float, b: float) -> float:
    if b == 0:
        if a == 0 or math.isnan(a):
            return math.nan
        neg = (a < 0) != (math.copysign(1.0, b) < 0)
        return -math.inf if neg else math.inf
    return a / b


def _pow(a: float, b: float) -> float:
    try:
        result = a**b
    except ZeroDivisionError:
        return math.inf
    except OverflowError:
        return math.inf if a > 0 or float(b).is_integer() and int(b) % 2 == 0 else -math.inf
    if isinstance(result, complex):
        return math.nan
    return result


def compile_expression(text: str, variable: str = "x") -> Optional[Compiled]:
    """Compiles an expression in one variable. Returns ``None`` if it cannot be parsed."""
    tokens = _tokenize(normalize_expression(text), variable)
    if not tokens:
        return None
    pos = 0

    def peek() -> Optional[Tuple[str, object]]:
        return tokens[pos] if pos < len(tokens) else None

    def parse_expr() -> Optional[Compiled]:
        nonlocal pos
        left = parse_term()
        if left is None:
            return None
        while True:
            tok = peek()
            if tok is not None and tok[0] == "op" and tok[1] in ("+", "-"):
                pos += 1
                right = parse_term()
                if right is None:
                    return None
                left = _binary(left, right, str(tok[1]))
            else:
                return left

    def parse_term() -> Optional[Compiled]:
        nonlocal pos
        left = parse_unary()
        if left is None:
            return None
        while True:
            tok = peek()
            if tok is not None and tok[0] == "op" and tok[1] in ("*", "/"):
                pos += 1
                right = parse_unary()
                if right is None:
                    return None
                left = _binary(left, right, str(tok[1]))
            else:
                return left

    def parse_unary() -> Optional[Compiled]:
        nonlocal pos
        tok = peek()
        if tok is not None and tok[0] == "op" and tok[1] in ("-", "+"):
            pos += 1
            inner = parse_unary()
            if inner is None:
                return None
            if tok[1] == "-":
                return lambda x, f=inner: -f(x)
            return inner
        return parse_power()

    def parse_power() -> Optional[Compiled]:
        nonlocal pos
        base = parse_atom()
        if base is None:
            return None
        tok = peek()
        if tok is not None and tok[0] == "op" and tok[1] == "^":
            pos += 1
            exp = parse_unary()
            if exp is None:
                return None
            return lambda x, b=base, e=exp: _pow(b(x), e(x))
        return base

    def parse_atom() -> Optional[Compiled]:
        nonlocal pos
        if pos >= len(tokens):
            return None
        tok = tokens[pos]
        pos += 1
        if tok[0] == "num":
            value = float(tok[1])  # type: ignore[arg-type]
            return lambda x, v=value: v
        if tok[0] == "var":
            return lambda x: x
        if tok[0] == "(":
            inner = parse_expr()
            if inner is None or pos >= len(tokens) or tokens[pos][0] != ")":
                return None
            pos += 1
            return inner
        return None

    tree = parse_expr()
    if tree is None or pos != len(tokens):
        return None
    return tree


def _binary(left: Compiled, right: Compiled, op: str) -> Compiled:
    if op == "+":
        return lambda x: left(x) + right(x)
    if op == "-":
        return lambda x: left(x) - right(x)
    if op == "*":
        return lambda x: _mul(left(x), right(x))
    return lambda x: _div(left(x), right(x))


def _mul(a: float, b: float) -> float:
    return a * b


def evaluate_arithmetic(text: str) -> Optional[float]:
    """Evaluates an expression with no variable, such as ``3 + 4 × 2``."""
    fn = compile_expression(text, "\u0000")
    if fn is None:
        return None
    value = fn(0.0)
    return value if math.isfinite(value) else None


_SAMPLE_POINTS = [-3.5, -2, -1, -0.5, 0, 0.75, 1, 2, 3.25, 5]


def expressions_equal(a: str, b: str, variable: str = "x") -> bool:
    """True when two expressions agree at every sample point (within floating-point tolerance)."""
    f = compile_expression(a, variable)
    g = compile_expression(b, variable)
    if f is None or g is None:
        return False
    for x in _SAMPLE_POINTS:
        fx = f(x)
        gx = g(x)
        if not math.isfinite(fx) or not math.isfinite(gx):
            if math.isfinite(fx) != math.isfinite(gx):
                return False
            continue
        if abs(fx - gx) > 1e-9 * max(1.0, abs(fx), abs(gx)):
            return False
    return True
