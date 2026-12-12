"""Number formatting helpers shared by the calculators and the question generator."""

from __future__ import annotations

import math
from typing import Union

from .._jsnum import js_round, to_fixed
from .rational import trim_decimal

Number = Union[int, float]


def format_int(n: Number) -> str:
    """``12500`` becomes ``"12,500"``. Always uses commas, so output is the same in every locale."""
    negative = n < 0
    digits = str(abs(int(n)))
    grouped = ""
    while len(digits) > 3:
        grouped = "," + digits[-3:] + grouped
        digits = digits[:-3]
    grouped = digits + grouped
    return f"-{grouped}" if negative else grouped


def round_to(value: Number, places: int) -> float:
    """Rounds half away from zero to ``places`` decimals (``1.005`` becomes ``1.01``)."""
    factor = 10**places
    scaled = abs(value) * factor
    rounded = js_round(scaled * (1 + 4 * 2.220446049250313e-16)) / factor
    return -rounded if value < 0 else rounded


def format_number(value: Number, places: int = 2) -> str:
    """Rounds to ``places`` decimals, groups thousands with commas and trims trailing zeros."""
    if isinstance(value, float) and not math.isfinite(value):
        return "NaN" if math.isnan(value) else ("Infinity" if value > 0 else "-Infinity")
    r = round_to(value, places)
    text_fixed = to_fixed(r, places)
    whole, _, frac = text_fixed.partition(".")
    text = f"{format_int(int(whole))}.{frac}" if frac else format_int(int(whole))
    sign = "-" if r < 0 and not text.startswith("-") else ""
    return trim_decimal(sign + text)


def paren(n: Union[int, str]) -> str:
    """Wraps negative numbers in brackets for use inside an expression: ``(-3)``."""
    text = str(n)
    return f"({text})" if text.startswith("-") else text


def signed(n: Number) -> str:
    """A signed term: ``+ 3`` or ``− 3``."""
    from .._jsnum import js_str

    return f"− {js_str(abs(n))}" if n < 0 else f"+ {js_str(n)}"


def term(coef: Number, variable: str) -> str:
    """Formats ``coef·x`` naturally: ``1x`` is ``x`` and ``-1x`` is ``−x``."""
    from .._jsnum import js_str

    if coef == 1:
        return variable
    if coef == -1:
        return f"−{variable}"
    return f"{'−' if coef < 0 else ''}{js_str(abs(coef))}{variable}"
