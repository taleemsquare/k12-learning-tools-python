"""Helpers that reproduce JavaScript number behaviour.

The Python edition is a faithful port of the TypeScript engine, so a few
primitives (number to text, ``Math.round``, ``toFixed``) are reproduced exactly.
That keeps seeds, prompts and answers identical between the two editions.
"""

from __future__ import annotations

import math
from decimal import ROUND_HALF_UP, Decimal
from typing import Union

Number = Union[int, float]

UINT32 = 0xFFFFFFFF


def to_uint32(value: Number) -> int:
    """JavaScript ``value >>> 0`` for finite numbers."""
    if isinstance(value, float):
        if not math.isfinite(value):
            return 0
        value = int(value)
    return int(value) & UINT32


def is_integer(value: object) -> bool:
    """JavaScript ``Number.isInteger``."""
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        return True
    if isinstance(value, float):
        return math.isfinite(value) and value == math.floor(value)
    return False


def js_round(value: float) -> float:
    """JavaScript ``Math.round`` (rounds halves up)."""
    if not math.isfinite(value):
        return value
    return float(math.floor(value + 0.5))


def js_str(value: Number) -> str:
    """JavaScript ``String(number)``: ``5.0`` becomes ``5`` and ``-0`` becomes ``0``."""
    if isinstance(value, bool):
        return str(int(value))
    if isinstance(value, int):
        return str(value)
    if math.isnan(value):
        return "NaN"
    if math.isinf(value):
        return "Infinity" if value > 0 else "-Infinity"
    if value == 0:
        return "0"
    if value == math.floor(value) and abs(value) < 1e21:
        return str(int(value))
    text = repr(value)
    if "e" not in text and "E" not in text:
        return text
    # Python switches to exponent form earlier than JavaScript does.
    exponent = int(text.lower().split("e")[1])
    if -7 <= exponent < 21:
        return format(Decimal(text), "f")
    mantissa, _, exp = text.lower().partition("e")
    sign = "+" if int(exp) >= 0 else "-"
    return f"{mantissa}e{sign}{abs(int(exp))}"


def to_fixed(value: float, places: int) -> str:
    """JavaScript ``Number.prototype.toFixed`` (exact value, ties round away from zero)."""
    if value == 0:
        value = 0.0
    quantum = Decimal(1).scaleb(-places)
    dec = Decimal(value).quantize(quantum, rounding=ROUND_HALF_UP)
    text = format(dec, "f")
    if dec == 0 and text.startswith("-"):
        text = text[1:]
    return text
