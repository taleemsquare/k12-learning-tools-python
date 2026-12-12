"""An independent exact evaluator used by the accuracy tests.

Deliberately shares no code with ``taleemsquare.math.expression`` (which is a
floating-point port of the TypeScript engine). This one works on
``fractions.Fraction`` only, so every comparison in the tests is exact.
"""

from __future__ import annotations

import re
from fractions import Fraction
from typing import Dict, List, Optional, Tuple

Num = Fraction

_SUP = {"²": "^2", "³": "^3", "⁴": "^4"}


def clean(text: str) -> str:
    out = text
    for k, v in _SUP.items():
        out = out.replace(k, v)
    out = (
        out.replace("−", "-").replace("–", "-").replace("×", "*").replace("÷", "/")
        .replace("·", "*").replace("[", "(").replace("]", ")")
    )
    out = re.sub(r"(?<=\d),(?=\d{3}\b)", "", out)
    return out


def mixed_to_expr(text: str) -> str:
    """'2 3/4' -> '(2+3/4)' so mixed numbers can be evaluated."""
    return re.sub(r"(?<![\d./])(\d+) (\d+)/(\d+)", r"(\1+\2/\3)", text)


class EvalError(ValueError):
    pass


_TOKEN = re.compile(r"\s*(\d+\.\d+|\.\d+|\d+|[a-zA-Z]|\*\*|[-+*/^()])")


def _tokens(text: str) -> List[str]:
    pos = 0
    out: List[str] = []
    text = text.strip()
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        if not m:
            raise EvalError(f"bad character at {pos} in {text!r}")
        out.append(m.group(1))
        pos = m.end()
    return out


def evaluate(text: str, variables: Optional[Dict[str, Num]] = None) -> Num:
    """Exact value of an arithmetic/algebra expression. Raises EvalError on bad input."""
    variables = variables or {}
    raw = _tokens(mixed_to_expr(clean(text)))
    # implicit multiplication
    toks: List[str] = []
    for t in raw:
        if toks:
            prev = toks[-1]
            prev_end = re.fullmatch(r"\d+\.\d+|\.\d+|\d+|[a-zA-Z]|\)", prev) is not None
            cur_start = re.fullmatch(r"\d+\.\d+|\.\d+|\d+|[a-zA-Z]|\(", t) is not None
            if prev_end and cur_start:
                toks.append("*")
        toks.append(t)
    pos = 0

    def peek() -> Optional[str]:
        return toks[pos] if pos < len(toks) else None

    def eat() -> str:
        nonlocal pos
        pos += 1
        return toks[pos - 1]

    def expr() -> Num:
        v = term()
        while peek() in ("+", "-"):
            op = eat()
            r = term()
            v = v + r if op == "+" else v - r
        return v

    def term() -> Num:
        v = unary()
        while peek() in ("*", "/"):
            op = eat()
            r = unary()
            if op == "*":
                v = v * r
            else:
                if r == 0:
                    raise EvalError("division by zero")
                v = v / r
        return v

    def unary() -> Num:
        if peek() == "-":
            eat()
            return -unary()
        if peek() == "+":
            eat()
            return unary()
        return power()

    def power() -> Num:
        base = atom()
        if peek() == "^":
            eat()
            exp = unary()
            if exp.denominator != 1:
                raise EvalError("non-integer exponent")
            return base ** int(exp)
        return base

    def atom() -> Num:
        t = peek()
        if t is None:
            raise EvalError("unexpected end")
        eat()
        if t == "(":
            v = expr()
            if peek() != ")":
                raise EvalError("missing )")
            eat()
            return v
        if re.fullmatch(r"\d+\.\d+|\.\d+|\d+", t):
            return Fraction(t)
        if re.fullmatch(r"[a-zA-Z]", t):
            if t not in variables:
                raise EvalError(f"unknown variable {t}")
            return variables[t]
        raise EvalError(f"unexpected {t}")

    v = expr()
    if pos != len(toks):
        raise EvalError(f"trailing tokens in {text!r}")
    return v


def num(text: str) -> Fraction:
    """Parses '1,250', '−3', '3/4', '2 3/4', '0.5', '25%' (percent sign dropped), '$4.50'."""
    t = clean(text).strip().replace("$", "").replace("%", "").strip()
    t = re.sub(r"^[a-zA-Z]\s*=\s*", "", t)
    return evaluate(t)


def is_simplest(fr: Fraction) -> bool:
    return True  # Fraction is always normalised; used for readability


def parse_poly(text: str) -> Dict[int, Fraction]:
    """Polynomial in x as {power: coefficient}. Handles '6x^2 - 4x + 5', 'x²', '−x'."""
    t = clean(text).replace(" ", "")
    if t in ("", "0"):
        return {}
    terms = re.findall(r"[+-]?[^+-]+", t)
    poly: Dict[int, Fraction] = {}
    for term in terms:
        m = re.fullmatch(r"([+-]?)(\d*\.?\d*)(x(?:\^(\d+))?)?", term)
        if not m or term in ("+", "-"):
            raise EvalError(f"bad term {term!r}")
        sign = -1 if m.group(1) == "-" else 1
        coef_text = m.group(2)
        has_x = m.group(3) is not None
        coef = Fraction(coef_text) if coef_text else Fraction(1)
        power = (int(m.group(4)) if m.group(4) else 1) if has_x else 0
        poly[power] = poly.get(power, Fraction(0)) + sign * coef
    return {p: c for p, c in poly.items() if c != 0}


def poly_mul(a: Dict[int, Fraction], b: Dict[int, Fraction]) -> Dict[int, Fraction]:
    out: Dict[int, Fraction] = {}
    for pa, ca in a.items():
        for pb, cb in b.items():
            out[pa + pb] = out.get(pa + pb, Fraction(0)) + ca * cb
    return {p: c for p, c in out.items() if c != 0}


def poly_derivative(a: Dict[int, Fraction]) -> Dict[int, Fraction]:
    return {p - 1: c * p for p, c in a.items() if p > 0}


def prime_factors(n: int) -> List[int]:
    out: List[int] = []
    d = 2
    while d * d <= n:
        while n % d == 0:
            out.append(d)
            n //= d
        d += 1
    if n > 1:
        out.append(n)
    return out


def split_equation(prompt: str) -> Tuple[str, str]:
    lhs, rhs = prompt.split("=", 1)
    return lhs, rhs
