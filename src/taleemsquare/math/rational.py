"""Exact rational arithmetic.

Values are :class:`fractions.Fraction`, so ``Fraction(6, -8)`` is already
``-3/4`` in lowest terms and nothing is ever rounded. This module adds the
parsing and formatting the calculators need ("1 1/2", "0.375", "3/4").
"""

from __future__ import annotations

import re
from fractions import Fraction
from math import gcd as _gcd
from typing import Optional

__all__ = [
    "Fraction",
    "format_decimal",
    "format_fraction",
    "format_mixed",
    "gcd",
    "is_terminating",
    "lcm",
    "parse_rational",
    "rat",
    "to_number",
    "trim_decimal",
]


def gcd(a: int, b: int) -> int:
    return _gcd(a, b)


def lcm(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return abs(a // _gcd(a, b) * b)


def rat(n: int, d: int = 1) -> Fraction:
    """Creates a rational in lowest terms. ``rat(6, -8)`` is ``-3/4``."""
    if d == 0:
        raise ValueError("denominator must not be zero")
    return Fraction(n, d)


def to_number(a: Fraction) -> float:
    return a.numerator / a.denominator


def format_fraction(a: Fraction) -> str:
    """``3/4``, ``-5/2`` or ``7`` for whole numbers."""
    return str(a.numerator) if a.denominator == 1 else f"{a.numerator}/{a.denominator}"


def format_mixed(a: Fraction) -> str:
    """Mixed number: ``2 1/4``, ``-1 1/2``, ``3/4`` or ``5``."""
    if a.denominator == 1:
        return str(a.numerator)
    whole = _trunc(a)
    if whole == 0:
        return format_fraction(a)
    rest = abs(a.numerator) % a.denominator
    return f"{whole} {rest}/{a.denominator}"


def _trunc(a: Fraction) -> int:
    q = abs(a.numerator) // a.denominator
    return -q if a.numerator < 0 else q


def is_terminating(a: Fraction) -> bool:
    """True when the decimal expansion ends (the denominator only has factors 2 and 5)."""
    d = a.denominator
    while d % 2 == 0:
        d //= 2
    while d % 5 == 0:
        d //= 5
    return d == 1


def trim_decimal(text: str) -> str:
    if "." not in text:
        return text
    trimmed = re.sub(r"0+$", "", text)
    trimmed = re.sub(r"\.$", "", trimmed)
    return "0" if trimmed == "-0" else trimmed


def format_decimal(a: Fraction, max_places: int = 6) -> str:
    """Exact decimal text for terminating fractions, rounded to ``max_places`` otherwise."""
    if is_terminating(a):
        negative = a.numerator < 0
        n = abs(a.numerator)
        whole = n // a.denominator
        n %= a.denominator
        digits = ""
        while n != 0 and len(digits) < 20:
            n *= 10
            digits += str(n // a.denominator)
            n %= a.denominator
        text = f"{whole}.{digits}" if digits else str(whole)
        return f"-{text}" if negative and text != "0" else text
    from .._jsnum import to_fixed

    return trim_decimal(to_fixed(to_number(a), max_places))


_MIXED = re.compile(r"^(-?)([0-9]+)\s+([0-9]+)\s*/\s*([0-9]+)$")
_FRAC = re.compile(r"^(-?[0-9]+)\s*/\s*(-?[0-9]+)$")
_DEC = re.compile(r"^(-?)([0-9]*)\.([0-9]+)$")
_INT = re.compile(r"^-?[0-9]+$")


def parse_rational(text: str) -> Optional[Fraction]:
    """Parses ``3/4``, ``-3/4``, ``1 1/2``, ``-2 3/5``, ``0.375``, ``-.5``, ``12`` or ``1,250``.

    Returns ``None`` when the text is not a number in one of those forms.
    """
    cleaned = text.strip().replace("−", "-").replace("–", "-")
    cleaned = re.sub(r",(?=[0-9]{3}\b)", "", cleaned)
    m = _MIXED.match(cleaned)
    if m:
        sign = -1 if m.group(1) == "-" else 1
        den = int(m.group(4))
        if den == 0:
            return None
        return Fraction(sign * (int(m.group(2)) * den + int(m.group(3))), den)
    m = _FRAC.match(cleaned)
    if m:
        den = int(m.group(2))
        if den == 0:
            return None
        return Fraction(int(m.group(1)), den)
    m = _DEC.match(cleaned)
    if m:
        sign = -1 if m.group(1) == "-" else 1
        digits = m.group(3)
        if len(digits) > 12:
            return None
        scale = 10 ** len(digits)
        return Fraction(sign * (int(m.group(2) or "0") * scale + int(digits)), scale)
    if _INT.match(cleaned):
        return Fraction(int(cleaned))
    return None
