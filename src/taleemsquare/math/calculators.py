"""Step-by-step calculators.

Every calculator returns a :class:`CalcResult` with the answer as display text
(``result``), a machine-readable ``value`` and a list of explained ``steps``.
Fractions are exact (:class:`fractions.Fraction`).

Bad input raises :class:`CalculatorInputError` (a ``ValueError``) with a message
that is safe to show to a student.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any, Dict, List, Optional, Sequence, Union

from .._jsnum import Number, is_integer, js_str
from ._calc_types import Step
from .fmt import format_int, format_number, round_to, signed, term
from .rational import (
    format_decimal,
    format_fraction,
    format_mixed,
    gcd,
    is_terminating,
    lcm,
    parse_rational,
    rat,
)

__all__ = [
    "CalcResult",
    "CalculatorInputError",
    "Step",
    "UNITS",
    "area",
    "celsius_to_fahrenheit",
    "combinations",
    "convert_units",
    "decimal_to_fraction",
    "describe_data",
    "fahrenheit_to_celsius",
    "fraction_calculator",
    "fraction_to_decimal",
    "improper_to_mixed",
    "line_through_points",
    "linear_expr",
    "mixed_to_improper",
    "percent_change",
    "percent_of",
    "perimeter",
    "permutations",
    "pythagorean",
    "ratio_to_fraction",
    "simple_probability",
    "simplify_fraction",
    "simplify_ratio",
    "solve_linear",
    "solve_proportion",
    "solve_quadratic",
    "solve_right_triangle",
    "solve_system",
    "standard_deviation",
    "trig_value",
    "unit_rate",
    "volume",
    "what_percent",
    "CALCULATORS",
]


@dataclass
class CalcResult:
    """The outcome of a calculator."""

    #: The answer as display text.
    result: str
    #: Machine-readable value (``Fraction``, ``int``, ``float``, ``list`` or ``dict``).
    value: Any
    steps: List[Step] = field(default_factory=list)

    def explain(self) -> str:
        """The result and every step as plain text, ready to print."""
        lines = [self.result]
        for i, s in enumerate(self.steps, 1):
            lines.append(f"{i}. {s.text}")
            if s.math:
                lines.extend(f"     {part}" for part in s.math.split("\n"))
        return "\n".join(lines)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "result": self.result,
            "value": _jsonable(self.value),
            "steps": [s.to_dict() for s in self.steps],
        }


def _jsonable(value: Any) -> Any:
    if isinstance(value, Fraction):
        return format_fraction(value)
    if isinstance(value, dict):
        return {k: _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    return value


class CalculatorInputError(ValueError):
    """The input cannot be used (for example a zero denominator)."""


def _require_finite(value: Number, label: str) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise CalculatorInputError(f"{label} must be a number")


def _require_positive(value: Number, label: str) -> None:
    _require_finite(value, label)
    if value <= 0:
        raise CalculatorInputError(f"{label} must be greater than zero")


def _num(value: float) -> Union[int, float]:
    """An ``int`` when the float is a whole number, so values print as 12 and not 12.0."""
    if isinstance(value, float) and math.isfinite(value) and value == math.floor(value):
        if abs(value) < 2**53:
            return int(value)
    return value


_ELLIPSIS = "\u2026"
_MINUS = "\u2212"
_DEG = "\u00b0"
_SAMPLE = "n \u2212 1 (sample)"
_POPULATION = "n (population)"


def _f(n: Number, places: int = 4) -> str:
    return format_number(n, places)


def _fmt(x: Fraction) -> str:
    return format_fraction(x)


# --------------------------------------------------------------------------- fractions

_FractionOps = ("+", "-", "×", "÷")


def _parse_or_raise(text: str, label: str) -> Fraction:
    value = parse_rational(text)
    if value is None:
        raise CalculatorInputError(
            f"{label} is not a fraction, mixed number or decimal (try 3/4, 1 1/2 or 0.5)"
        )
    return value


_SIMPLIFY_RE = re.compile(r"^\s*(-?[0-9]+)\s*/\s*(-?[0-9]+)\s*$")


def simplify_fraction(text: str) -> CalcResult:
    """Simplifies a fraction and explains the greatest common factor.

    >>> simplify_fraction("18/24").result
    '3/4'
    """
    m = _SIMPLIFY_RE.match(text)
    if not m:
        raise CalculatorInputError("Enter a fraction such as 18/24")
    n, d = int(m.group(1)), int(m.group(2))
    if d == 0:
        raise CalculatorInputError("The denominator cannot be zero")
    value = rat(n, d)
    g = gcd(n, d)
    steps: List[Step] = []
    if g <= 1:
        steps.append(
            Step(f"{n} and {d} share no factor greater than 1, so {n}/{d} is already in simplest form.")
        )
    else:
        steps.append(
            Step(
                f"Find the greatest common factor of {n} and {d}.",
                f"GCF({abs(n)}, {abs(d)}) = {g}",
            )
        )
        steps.append(
            Step(
                "Divide the numerator and the denominator by it.",
                f"{n} ÷ {g} = {n // g},  {d} ÷ {g} = {d // g}",
            )
        )
    if value.denominator != 1 and abs(value.numerator) > value.denominator:
        steps.append(Step("As a mixed number:", format_mixed(value)))
    return CalcResult(format_fraction(value), value, steps)


def fraction_calculator(a: str, op: str, b: str) -> CalcResult:
    """Adds, subtracts, multiplies or divides two fractions, mixed numbers or decimals.

    ``op`` is one of ``+``, ``-``, ``×`` (or ``*``, ``x``) and ``÷`` (or ``/``).

    >>> fraction_calculator("3/4", "+", "1/6").result
    '11/12'
    """
    op = {"*": "×", "x": "×", "X": "×", "/": "÷", "−": "-"}.get(op, op)
    if op not in _FractionOps:
        raise CalculatorInputError("The operation must be +, -, × or ÷")
    x = _parse_or_raise(a, "The first number")
    y = _parse_or_raise(b, "The second number")
    steps: List[Step] = []
    if " " in a.strip() or " " in b.strip() or "." in a or "." in b:
        steps.append(Step("Write both numbers as fractions.", f"{_fmt(x)} {op} {_fmt(y)}"))
    if op in ("+", "-"):
        common = lcm(x.denominator, y.denominator)
        xn = x.numerator * (common // x.denominator)
        yn = y.numerator * (common // y.denominator)
        if x.denominator != y.denominator:
            steps.append(
                Step(
                    f"Use a common denominator. The least common multiple of {x.denominator} and "
                    f"{y.denominator} is {common}.",
                    f"{_fmt(x)} = {xn}/{common},  {_fmt(y)} = {yn}/{common}",
                )
            )
        top = xn + yn if op == "+" else xn - yn
        steps.append(
            Step(
                f"{'Add' if op == '+' else 'Subtract'} the numerators and keep the denominator.",
                f"{xn}/{common} {op} {yn}/{common} = {top}/{common}",
            )
        )
        value = x + y if op == "+" else x - y
    elif op == "×":
        steps.append(
            Step(
                "Multiply the numerators together and the denominators together.",
                f"({x.numerator} × {y.numerator}) / ({x.denominator} × {y.denominator}) = "
                f"{x.numerator * y.numerator}/{x.denominator * y.denominator}",
            )
        )
        value = x * y
    else:
        if y.numerator == 0:
            raise CalculatorInputError("You cannot divide by zero")
        steps.append(
            Step(
                "Dividing by a fraction is the same as multiplying by its reciprocal (flip it).",
                f"{_fmt(x)} ÷ {_fmt(y)} = {_fmt(x)} × {y.denominator}/{y.numerator}",
            )
        )
        steps.append(
            Step(
                "Multiply across.",
                f"({x.numerator} × {y.denominator}) / ({x.denominator} × {y.numerator}) = "
                f"{x.numerator * y.denominator}/{x.denominator * y.numerator}",
            )
        )
        value = x / y
    steps.append(Step("Simplify.", format_fraction(value)))
    if value.denominator != 1 and abs(value.numerator) > value.denominator:
        steps.append(Step("As a mixed number:", format_mixed(value)))
    if is_terminating(value) and value.denominator != 1:
        steps.append(Step("As a decimal:", format_decimal(value)))
    return CalcResult(format_fraction(value), value, steps)


_MIXED_RE = re.compile(r"^\s*(-?)([0-9]+)\s+([0-9]+)\s*/\s*([0-9]+)\s*$")


def mixed_to_improper(text: str) -> CalcResult:
    """Converts a mixed number such as ``2 3/4`` to an improper fraction."""
    m = _MIXED_RE.match(text)
    if not m:
        raise CalculatorInputError("Enter a mixed number such as 2 3/4")
    sign = -1 if m.group(1) else 1
    whole, n, d = int(m.group(2)), int(m.group(3)), int(m.group(4))
    if d == 0:
        raise CalculatorInputError("The denominator cannot be zero")
    top = whole * d + n
    value = rat(sign * top, d)
    steps = [
        Step(
            "Multiply the whole number by the denominator, then add the numerator.",
            f"{whole} × {d} + {n} = {top}",
        ),
        Step("Put that over the same denominator.", f"{'-' if sign < 0 else ''}{top}/{d}"),
    ]
    if gcd(top, d) > 1:
        steps.append(Step("Simplify.", format_fraction(value)))
    return CalcResult(format_fraction(value), value, steps)


_IMPROPER_RE = re.compile(r"^\s*(-?[0-9]+)\s*/\s*([0-9]+)\s*$")


def improper_to_mixed(text: str) -> CalcResult:
    """Converts an improper fraction such as ``11/4`` to a mixed number."""
    m = _IMPROPER_RE.match(text)
    if not m:
        raise CalculatorInputError("Enter a fraction such as 11/4")
    n, d = int(m.group(1)), int(m.group(2))
    if d == 0:
        raise CalculatorInputError("The denominator cannot be zero")
    value = rat(n, d)
    whole = abs(n) // d
    rest = abs(n) % d
    return CalcResult(
        format_mixed(value),
        value,
        [
            Step(f"Divide {abs(n)} by {d}.", f"{abs(n)} ÷ {d} = {whole} remainder {rest}"),
            Step(
                "The quotient is the whole number and the remainder goes over the denominator.",
                format_mixed(value),
            ),
        ],
    )


def fraction_to_decimal(text: str) -> CalcResult:
    """Converts a fraction or mixed number to a decimal, explaining repeating decimals."""
    value = _parse_or_raise(text, "The number")
    decimal = format_decimal(value, 6)
    steps = [
        Step(
            f"Divide the numerator by the denominator: {value.numerator} ÷ {value.denominator}.",
            f"{format_fraction(value)} = {decimal}{'' if is_terminating(value) else '…'}",
        )
    ]
    if not is_terminating(value):
        steps.append(
            Step(
                "The denominator has a prime factor other than 2 or 5, so the decimal repeats "
                "forever. It is shown rounded to 6 places."
            )
        )
    return CalcResult(decimal, value.numerator / value.denominator, steps)


_DECIMAL_RE = re.compile(r"^\s*(-?)([0-9]*)\.([0-9]+)\s*$")


def decimal_to_fraction(text: str) -> CalcResult:
    """Converts a decimal such as ``0.375`` to a fraction in simplest form."""
    m = _DECIMAL_RE.match(text)
    if not m:
        raise CalculatorInputError("Enter a decimal such as 0.375")
    places = len(m.group(3))
    scale = 10**places
    raw = int((m.group(2) or "0") + m.group(3)) * (-1 if m.group(1) else 1)
    value = rat(raw, scale)
    return CalcResult(
        format_fraction(value),
        value,
        [
            Step(
                f"There {'is 1 digit' if places == 1 else f'are {places} digits'} after the decimal "
                f"point, so write it over {scale}.",
                f"{text.strip()} = {raw}/{scale}",
            ),
            Step("Simplify.", format_fraction(value)),
        ],
    )


# ----------------------------------------------------------------------------- algebra


def _r(value: Union[int, float, str, Fraction]) -> Fraction:
    if isinstance(value, Fraction):
        return value
    parsed = parse_rational(js_str(value) if not isinstance(value, str) else value)
    if parsed is None:
        raise CalculatorInputError(f"{value} is not a number this calculator accepts")
    return parsed


def linear_expr(coef: Fraction, constant: Fraction, variable: str = "x") -> str:
    """``3x + 1/2``, ``−x − 4``, ``2/3x`` or ``5`` (no variable term when the coefficient is 0)."""
    parts: List[str] = []
    if coef.numerator != 0:
        c = _fmt(abs(coef))
        body = variable if c == "1" else f"{c}{variable}"
        parts.append(f"−{body}" if coef < 0 else body)
    if constant.numerator != 0 or not parts:
        k = _fmt(abs(constant))
        if not parts:
            parts.append(f"−{k}" if constant < 0 else k)
        else:
            parts.append(f"− {k}" if constant < 0 else f"+ {k}")
    return " ".join(parts)


def solve_linear(
    a: Union[int, float, str],
    b: Union[int, float, str],
    c: Union[int, float, str],
    d: Union[int, float, str],
    variable: str = "x",
) -> CalcResult:
    """Solves ``a·x + b = c·x + d`` exactly (coefficients may be fractions or decimals).

    Pass ``c = 0`` for the simpler ``a·x + b = d``. The value is a ``Fraction``, or
    ``"all"`` / ``"none"`` when there are infinitely many or no solutions.
    """
    A, B, C, D = _r(a), _r(b), _r(c), _r(d)
    lhs = linear_expr(A, B, variable)
    rhs = linear_expr(C, D, variable)
    steps = [Step("Start with the equation.", f"{lhs} = {rhs}")]
    coef = A - C
    constant = D - B
    if C.numerator != 0:
        steps.append(
            Step(
                f"Collect the {variable} terms on the left by subtracting {_fmt(C)}{variable} from both sides.",
                f"{linear_expr(coef, B, variable)} = {_fmt(D)}",
            )
        )
    if B.numerator != 0:
        steps.append(
            Step(
                f"{'Subtract' if B > 0 else 'Add'} {_fmt(abs(B))} {'from' if B > 0 else 'to'} both sides.",
                f"{linear_expr(coef, Fraction(0), variable)} = {_fmt(constant)}",
            )
        )
    if coef.numerator == 0:
        value = "all" if constant.numerator == 0 else "none"
        steps.append(
            Step(
                f"Both sides are always equal, so every value of {variable} works."
                if value == "all"
                else "The left side is always 0 but the right side is not, so there is no solution."
            )
        )
        return CalcResult(
            "Infinitely many solutions" if value == "all" else "No solution", value, steps
        )
    value_f = constant / coef
    if not (coef.numerator == 1 and coef.denominator == 1):
        steps.append(
            Step(
                f"Divide both sides by {_fmt(coef)}.",
                f"{variable} = {_fmt(constant)} ÷ {_fmt(coef)} = {_fmt(value_f)}",
            )
        )
    left = A * value_f + B
    right = C * value_f + D
    steps.append(
        Step("Check by substituting back in: both sides are equal.", f"{_fmt(left)} = {_fmt(right)}")
    )
    approx = (
        ""
        if value_f.denominator == 1
        else f" (≈ {_f(value_f.numerator / value_f.denominator, 4)})"
    )
    return CalcResult(f"{variable} = {_fmt(value_f)}{approx}", value_f, steps)


def solve_system(a1: int, b1: int, c1: int, a2: int, b2: int, c2: int) -> CalcResult:
    """Solves ``a1·x + b1·y = c1`` and ``a2·x + b2·y = c2`` with whole-number coefficients.

    The value is ``{"x": Fraction, "y": Fraction}``, or ``"none"`` / ``"infinite"``.
    """
    for v in (a1, b1, c1, a2, b2, c2):
        if not is_integer(v):
            raise CalculatorInputError("Use whole-number coefficients")
    a1, b1, c1, a2, b2, c2 = (int(v) for v in (a1, b1, c1, a2, b2, c2))
    det = a1 * b2 - a2 * b1
    steps = [
        Step(
            "Write the two equations.",
            f"{term(a1, 'x')} {signed(b1)}y = {c1}\n{term(a2, 'x')} {signed(b2)}y = {c2}",
        ),
        Step("Find the determinant a1·b2 − a2·b1.", f"{a1}·{b2} − {a2}·{b1} = {det}"),
    ]
    if det == 0:
        consistent = a1 * c2 - a2 * c1 == 0 and b1 * c2 - b2 * c1 == 0
        steps.append(
            Step(
                "The equations describe the same line, so there are infinitely many solutions."
                if consistent
                else "The lines are parallel and never meet, so there is no solution."
            )
        )
        return CalcResult(
            "Infinitely many solutions" if consistent else "No solution",
            "infinite" if consistent else "none",
            steps,
        )
    x = rat(c1 * b2 - c2 * b1, det)
    y = rat(a1 * c2 - a2 * c1, det)
    steps.append(
        Step(
            "Eliminate y to find x.",
            f"x = ({c1}·{b2} − {c2}·{b1}) / {det} = {_fmt(x)}",
        )
    )
    steps.append(
        Step(
            "Eliminate x to find y.",
            f"y = ({a1}·{c2} − {a2}·{c1}) / {det} = {_fmt(y)}",
        )
    )
    return CalcResult(f"x = {_fmt(x)}, y = {_fmt(y)}", {"x": x, "y": y}, steps)


def line_through_points(x1: int, y1: int, x2: int, y2: int) -> CalcResult:
    """Slope, y-intercept and equation of the line through two points (whole numbers)."""
    for v in (x1, y1, x2, y2):
        if not is_integer(v):
            raise CalculatorInputError("Use whole-number coordinates")
    x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
    if x1 == x2 and y1 == y2:
        raise CalculatorInputError("The two points must be different")
    if x1 == x2:
        return CalcResult(
            f"x = {x1} (vertical line, slope undefined)",
            {"slope": "undefined", "intercept": None},
            [
                Step(
                    "Both points have the same x-coordinate, so the line is vertical and its slope is undefined."
                )
            ],
        )
    m = rat(y2 - y1, x2 - x1)
    b = rat(y1) - m * rat(x1)
    b_text = "" if b.numerator == 0 else f" {'−' if b < 0 else '+'} {_fmt(b).replace('-', '', 1)}"
    return CalcResult(
        f"y = {_fmt(m)}x{b_text}",
        {"slope": m, "intercept": b},
        [
            Step(
                "Slope is the change in y divided by the change in x.",
                f"m = ({y2} − {y1}) / ({x2} − {x1}) = {_fmt(m)}",
            ),
            Step(
                "Substitute one point into y = mx + b to find b.",
                f"{y1} = {_fmt(m)}·{x1} + b  →  b = {_fmt(b)}",
            ),
        ],
    )


def solve_quadratic(a: Number, b: Number, c: Number) -> CalcResult:
    """Real roots of ``ax² + bx + c = 0`` with the discriminant explained. Value: sorted list."""
    if a == 0:
        raise CalculatorInputError("a cannot be 0 in a quadratic equation")
    for v in (a, b, c):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise CalculatorInputError("Coefficients must be numbers")
    disc = b * b - 4 * a * c
    steps = [
        Step(
            "Find the discriminant b² − 4ac.",
            f"{js_str(b)}² − 4·{js_str(a)}·{js_str(c)} = {js_str(disc)}",
        )
    ]
    if disc < 0:
        steps.append(Step("The discriminant is negative, so there are no real solutions."))
        return CalcResult("No real solutions", [], steps)
    sq = math.sqrt(disc)
    if disc == 0:
        roots = [-b / (2 * a)]
    else:
        roots = sorted([(-b - sq) / (2 * a), (-b + sq) / (2 * a)])
    steps.append(
        Step(
            "Use the quadratic formula x = (−b ± √(b² − 4ac)) / 2a.",
            f"x = ({js_str(-b)} ± √{js_str(disc)}) / {js_str(2 * a)}",
        )
    )
    steps.append(
        Step(
            "The discriminant is zero, so there is one repeated root."
            if disc == 0
            else "Work out both signs.",
            ",  ".join(f"x = {_f(x, 4)}" for x in roots),
        )
    )
    return CalcResult(" or ".join(f"x = {_f(x, 4)}" for x in roots), [_num(x) for x in roots], steps)


# ---------------------------------------------------------------------------- geometry


def area(kind: str, **dims: Number) -> CalcResult:
    """Area of a 2D shape with the formula used.

    ``kind`` is ``rectangle`` (``length``, ``width``), ``square`` (``side``),
    ``triangle`` (``base``, ``height``), ``circle`` (``radius``),
    ``trapezoid`` (``a``, ``b``, ``height``) or ``parallelogram`` (``base``, ``height``).
    """
    d = _dims(kind, dims)
    if kind == "rectangle":
        _require_positive(d["length"], "Length")
        _require_positive(d["width"], "Width")
        value = d["length"] * d["width"]
        steps = [
            Step(
                "Area of a rectangle = length × width.",
                f"{_f(d['length'])} × {_f(d['width'])} = {_f(value)}",
            )
        ]
    elif kind == "square":
        _require_positive(d["side"], "Side")
        value = d["side"] * d["side"]
        steps = [
            Step(
                "Area of a square = side × side.",
                f"{_f(d['side'])} × {_f(d['side'])} = {_f(value)}",
            )
        ]
    elif kind == "triangle":
        _require_positive(d["base"], "Base")
        _require_positive(d["height"], "Height")
        value = d["base"] * d["height"] / 2
        steps = [
            Step(
                "Area of a triangle = ½ × base × height.",
                f"½ × {_f(d['base'])} × {_f(d['height'])} = {_f(value)}",
            )
        ]
    elif kind == "circle":
        _require_positive(d["radius"], "Radius")
        value = math.pi * d["radius"] * d["radius"]
        steps = [
            Step(
                "Area of a circle = π × r².",
                f"π × {_f(d['radius'])}² ≈ {_f(value, 2)}",
            )
        ]
    elif kind == "trapezoid":
        _require_positive(d["a"], "Base a")
        _require_positive(d["b"], "Base b")
        _require_positive(d["height"], "Height")
        value = ((d["a"] + d["b"]) / 2) * d["height"]
        steps = [
            Step(
                "Area of a trapezoid = ½ × (a + b) × height.",
                f"½ × ({_f(d['a'])} + {_f(d['b'])}) × {_f(d['height'])} = {_f(value)}",
            )
        ]
    else:  # parallelogram
        _require_positive(d["base"], "Base")
        _require_positive(d["height"], "Height")
        value = d["base"] * d["height"]
        steps = [
            Step(
                "Area of a parallelogram = base × height.",
                f"{_f(d['base'])} × {_f(d['height'])} = {_f(value)}",
            )
        ]
    value = round_to(value, 10)
    return CalcResult(_f(value, 2 if kind == "circle" else 4), _num(value), steps)


_SHAPE_DIMS: Dict[str, Sequence[str]] = {
    "rectangle": ("length", "width"),
    "square": ("side",),
    "triangle": ("base", "height"),
    "circle": ("radius",),
    "trapezoid": ("a", "b", "height"),
    "parallelogram": ("base", "height"),
    "perimeter:rectangle": ("length", "width"),
    "perimeter:square": ("side",),
    "perimeter:triangle": ("a", "b", "c"),
    "perimeter:circle": ("radius",),
    "rectangular-prism": ("length", "width", "height"),
    "cube": ("side",),
    "cylinder": ("radius", "height"),
    "cone": ("radius", "height"),
    "sphere": ("radius",),
}


def _dims(kind: str, dims: Dict[str, Number], scope: str = "") -> Dict[str, Number]:
    key = f"{scope}{kind}"
    if key not in _SHAPE_DIMS:
        raise CalculatorInputError(f"Unknown shape \"{kind}\"")
    needed = _SHAPE_DIMS[key]
    missing = [n for n in needed if n not in dims]
    if missing:
        raise CalculatorInputError(f"A {kind} needs: {', '.join(needed)}")
    extra = [n for n in dims if n not in needed]
    if extra:
        raise CalculatorInputError(f"A {kind} only needs: {', '.join(needed)}")
    return dict(dims)


def perimeter(kind: str, **dims: Number) -> CalcResult:
    """Perimeter (or circumference) of a shape.

    ``kind`` is ``rectangle`` (``length``, ``width``), ``square`` (``side``),
    ``triangle`` (``a``, ``b``, ``c``) or ``circle`` (``radius``).
    """
    d = _dims(kind, dims, "perimeter:")
    if kind == "rectangle":
        _require_positive(d["length"], "Length")
        _require_positive(d["width"], "Width")
        value = 2 * (d["length"] + d["width"])
        step = Step(
            "Perimeter of a rectangle = 2 × (length + width).",
            f"2 × ({_f(d['length'])} + {_f(d['width'])}) = {_f(value)}",
        )
    elif kind == "square":
        _require_positive(d["side"], "Side")
        value = 4 * d["side"]
        step = Step("Perimeter of a square = 4 × side.", f"4 × {_f(d['side'])} = {_f(value)}")
    elif kind == "triangle":
        a, b, c = d["a"], d["b"], d["c"]
        for s in (a, b, c):
            _require_positive(s, "Each side")
        if a + b <= c or a + c <= b or b + c <= a:
            raise CalculatorInputError(
                "These sides cannot make a triangle (each side must be shorter than the other two added together)"
            )
        value = a + b + c
        step = Step("Add the three sides.", f"{_f(a)} + {_f(b)} + {_f(c)} = {_f(value)}")
    else:
        _require_positive(d["radius"], "Radius")
        value = 2 * math.pi * d["radius"]
        step = Step(
            "Circumference = 2 × π × r.",
            f"2 × π × {_f(d['radius'])} ≈ {_f(value, 2)}",
        )
    value = round_to(value, 10)
    return CalcResult(_f(value, 2 if kind == "circle" else 4), _num(value), [step])


def volume(kind: str, **dims: Number) -> CalcResult:
    """Volume of a solid.

    ``kind`` is ``rectangular-prism`` (``length``, ``width``, ``height``), ``cube`` (``side``),
    ``cylinder`` or ``cone`` (``radius``, ``height``) or ``sphere`` (``radius``).
    """
    d = _dims(kind, dims)
    if kind == "rectangular-prism":
        for v in (d["length"], d["width"], d["height"]):
            _require_positive(v, "Each edge")
        value = d["length"] * d["width"] * d["height"]
        step = Step(
            "Volume = length × width × height.",
            f"{_f(d['length'])} × {_f(d['width'])} × {_f(d['height'])} = {_f(value)}",
        )
    elif kind == "cube":
        _require_positive(d["side"], "Side")
        value = d["side"] ** 3
        step = Step("Volume of a cube = side³.", f"{_f(d['side'])}³ = {_f(value)}")
    elif kind == "cylinder":
        _require_positive(d["radius"], "Radius")
        _require_positive(d["height"], "Height")
        value = math.pi * d["radius"] ** 2 * d["height"]
        step = Step(
            "Volume of a cylinder = π × r² × h.",
            f"π × {_f(d['radius'])}² × {_f(d['height'])} ≈ {_f(value, 2)}",
        )
    elif kind == "cone":
        _require_positive(d["radius"], "Radius")
        _require_positive(d["height"], "Height")
        value = math.pi * d["radius"] ** 2 * d["height"] / 3
        step = Step(
            "Volume of a cone = ⅓ × π × r² × h.",
            f"⅓ × π × {_f(d['radius'])}² × {_f(d['height'])} ≈ {_f(value, 2)}",
        )
    else:
        _require_positive(d["radius"], "Radius")
        value = (4 / 3) * math.pi * d["radius"] ** 3
        step = Step(
            "Volume of a sphere = 4/3 × π × r³.",
            f"4/3 × π × {_f(d['radius'])}³ ≈ {_f(value, 2)}",
        )
    value = round_to(value, 10)
    curved = kind in ("cylinder", "cone", "sphere")
    return CalcResult(_f(value, 2 if curved else 4), _num(value), [step])


def pythagorean(a: Optional[Number], b: Optional[Number], c: Optional[Number]) -> CalcResult:
    """Pythagorean theorem. Pass two sides and ``None`` for the unknown one (``c`` is the hypotenuse)."""
    known = len([v for v in (a, b, c) if v is not None])
    if known != 2:
        raise CalculatorInputError("Give exactly two of the three sides")
    if c is None:
        assert a is not None and b is not None
        _require_positive(a, "Side a")
        _require_positive(b, "Side b")
        value = math.sqrt(a**2 + b**2)
        text = f"c = √({_f(a)}² + {_f(b)}²) = √{_f(a**2 + b**2)}"
    else:
        leg = a if a is not None else b
        assert leg is not None
        _require_positive(leg, "The known leg")
        _require_positive(c, "Hypotenuse")
        if leg >= c:
            raise CalculatorInputError("The hypotenuse must be the longest side")
        value = math.sqrt(c**2 - leg**2)
        text = f"missing leg = √({_f(c)}² − {_f(leg)}²) = √{_f(c**2 - leg**2)}"
    value = round_to(value, 10)
    return CalcResult(
        _f(value, 4),
        _num(value),
        [
            Step(
                "In a right triangle, a² + b² = c², where c is the hypotenuse (the side opposite the right angle).",
                text,
            ),
            Step(
                "Take the square root."
                if is_integer(value)
                else "Take the square root and round.",
                f"≈ {_f(value, 4)}",
            ),
        ],
    )


# ---------------------------------------------------------------------------- statistics


def _clean_data(values: Sequence[Number]) -> List[Number]:
    if len(values) == 0:
        raise CalculatorInputError("Enter at least one number")
    for v in values:
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise CalculatorInputError("Every value must be a number")
    return list(values)


def describe_data(values: Sequence[Number]) -> CalcResult:
    """Mean, median, mode and range with the working shown.

    The value is a dict with ``count, sum, mean, median, modes, range, min, max``.
    """
    data = _clean_data(values)
    ordered = sorted(data)
    count = len(data)
    total = round_to(_js_sum(data), 10)
    mean = round_to(total / count, 10)
    mid = count // 2
    median = ordered[mid] if count % 2 == 1 else round_to((ordered[mid - 1] + ordered[mid]) / 2, 10)
    freq: Dict[Number, int] = {}
    for v in ordered:
        freq[v] = freq.get(v, 0) + 1
    top = max(freq.values())
    modes = [] if top == 1 else [v for v, n in freq.items() if n == top]
    low, high = ordered[0], ordered[-1]
    rng = round_to(high - low, 10)
    value = {
        "count": count,
        "sum": _num(total),
        "mean": _num(mean),
        "median": _num(float(median)),
        "modes": modes,
        "range": _num(rng),
        "min": low,
        "max": high,
    }
    result = (
        f"mean {_f(mean)}, median {_f(median)}, mode "
        f"{', '.join(_f(m) for m in modes) if modes else 'none'}, range {_f(rng)}"
    )
    return CalcResult(
        result,
        value,
        [
            Step("Put the values in order.", ", ".join(_f(v) for v in ordered)),
            Step(
                "Mean: add the values and divide by how many there are.",
                f"{_f(total)} ÷ {count} = {_f(mean)}",
            ),
            Step(
                "Median: the middle value."
                if count % 2 == 1
                else "Median: the average of the two middle values.",
                _f(median),
            ),
            Step(
                "Mode: the value that appears most often.",
                ", ".join(_f(m) for m in modes) if modes else "No value repeats, so there is no mode.",
            ),
            Step(
                "Range: largest value minus smallest value.",
                f"{_f(high)} − {_f(low)} = {_f(rng)}",
            ),
        ],
    )


def _js_sum(values: Sequence[Number]) -> float:
    total = 0.0
    for v in values:
        total += v
    return total


def standard_deviation(values: Sequence[Number], sample: bool = False) -> CalcResult:
    """Population (default) or sample standard deviation."""
    data = _clean_data(values)
    if sample and len(data) < 2:
        raise CalculatorInputError("A sample needs at least two values")
    mean = _js_sum(data) / len(data)
    squares = 0.0
    for v in data:
        squares += (v - mean) ** 2
    variance = squares / (len(data) - 1 if sample else len(data))
    value = round_to(math.sqrt(variance), 10)
    return CalcResult(
        _f(value, 4),
        _num(value),
        [
            Step("Find the mean.", _f(mean)),
            Step("Add up the squared distances from the mean.", _f(squares)),
            Step(
                f"Divide by {'n − 1 (sample)' if sample else 'n (population)'} to get the variance.",
                _f(variance),
            ),
            Step("Take the square root.", _f(value)),
        ],
    )


# ------------------------------------------------------------------------------ percent


def percent_of(percent: Number, whole: Number) -> CalcResult:
    """What is ``percent``% of ``whole``?"""
    _require_finite(percent, "Percent")
    _require_finite(whole, "Number")
    value = round_to((percent / 100) * whole, 10)
    return CalcResult(
        _f(value, 4),
        _num(value),
        [
            Step(
                "Percent means 'out of 100', so write the percent as a decimal.",
                f"{format_number(percent, 6)}% = {format_number(percent / 100, 8)}",
            ),
            Step(
                "Multiply by the number.",
                f"{format_number(percent / 100, 8)} × {format_number(whole, 6)} = {_f(value, 4)}",
            ),
        ],
    )


def what_percent(part: Number, whole: Number) -> CalcResult:
    """``part`` is what percent of ``whole``?"""
    _require_finite(part, "Part")
    _require_positive(abs(whole), "Whole")
    value = round_to((part / whole) * 100, 10)
    return CalcResult(
        f"{_f(value, 2)}%",
        _num(value),
        [
            Step(
                "Divide the part by the whole.",
                f"{format_number(part, 6)} ÷ {format_number(whole, 6)} = {format_number(part / whole, 6)}",
            ),
            Step(
                "Multiply by 100 to turn the decimal into a percent.",
                f"{format_number(part / whole, 6)} × 100 = {_f(value, 2)}%",
            ),
        ],
    )


def percent_change(from_value: Number, to_value: Number) -> CalcResult:
    """Percent increase or decrease from ``from_value`` to ``to_value``."""
    _require_finite(to_value, "New value")
    _require_positive(abs(from_value), "Original value")
    change = to_value - from_value
    value = round_to((change / abs(from_value)) * 100, 10)
    word = "increase" if change >= 0 else "decrease"
    return CalcResult(
        f"{_f(abs(value), 2)}% {word}",
        _num(value),
        [
            Step(
                "Find the change.",
                f"{format_number(to_value, 6)} − {format_number(from_value, 6)} = {format_number(change, 6)}",
            ),
            Step(
                "Divide the change by the original value.",
                f"{format_number(change, 6)} ÷ {format_number(from_value, 6)} = {format_number(change / from_value, 6)}",
            ),
            Step(
                f"Multiply by 100. A {'positive' if change >= 0 else 'negative'} result is a percent {word}.",
                f"{_f(value, 2)}%",
            ),
        ],
    )


def simplify_ratio(*parts: int) -> CalcResult:
    """Simplifies a ratio of whole numbers, e.g. ``12:18`` becomes ``2:3``."""
    if len(parts) < 2:
        raise CalculatorInputError("A ratio needs at least two parts")
    for p in parts:
        if not is_integer(p) or p <= 0:
            raise CalculatorInputError("Each part of the ratio must be a whole number greater than zero")
    ints = [int(p) for p in parts]
    g = ints[0]
    for p in ints[1:]:
        g = gcd(g, p)
    value = [p // g for p in ints]
    return CalcResult(
        ":".join(str(v) for v in value),
        value,
        [
            Step("Find the greatest common factor of all the parts.", f"GCF = {g}"),
            Step(
                "Divide every part by it.",
                f"{':'.join(str(p) for p in ints)} = {':'.join(str(v) for v in value)}",
            ),
        ],
    )


def solve_proportion(
    a: Optional[Number], b: Optional[Number], c: Optional[Number], d: Optional[Number]
) -> CalcResult:
    """Solves ``a/b = c/d`` when exactly one of the four values is ``None``."""
    values = [a, b, c, d]
    if len([v for v in values if v is None]) != 1:
        raise CalculatorInputError("Leave exactly one of the four values empty")
    for v in values:
        if v is not None:
            _require_finite(v, "Each value")

    def show(v: Optional[Number]) -> str:
        return "x" if v is None else format_number(v, 6)

    eq = f"{show(a)}/{show(b)} = {show(c)}/{show(d)}"
    try:
        if a is None:
            assert b is not None and c is not None and d is not None
            value = (b * c) / d
            text = f"x = {show(b)} × {show(c)} ÷ {show(d)}"
        elif b is None:
            assert c is not None and d is not None
            value = (a * d) / c
            text = f"x = {show(a)} × {show(d)} ÷ {show(c)}"
        elif c is None:
            assert d is not None
            value = (a * d) / b
            text = f"x = {show(a)} × {show(d)} ÷ {show(b)}"
        else:
            assert b is not None
            value = (b * c) / a
            text = f"x = {show(b)} × {show(c)} ÷ {show(a)}"
    except ZeroDivisionError:
        raise CalculatorInputError("This proportion has no solution (division by zero)") from None
    if not math.isfinite(value):
        raise CalculatorInputError("This proportion has no solution (division by zero)")
    value = round_to(value, 10)
    return CalcResult(
        f"x = {_f(value, 4)}",
        _num(value),
        [
            Step("Cross-multiply: the product of the diagonals is equal.", eq),
            Step("Solve for x.", f"{text} = {_f(value, 4)}"),
        ],
    )


def unit_rate(amount: Number, units: Number, unit_label: str = "unit") -> CalcResult:
    """Unit rate: ``amount`` per one of ``units``, e.g. 150 miles in 3 hours is 50 per hour."""
    _require_finite(amount, "Amount")
    _require_positive(units, "Number of units")
    value = round_to(amount / units, 10)
    return CalcResult(
        f"{_f(value, 4)} per {unit_label}",
        _num(value),
        [
            Step(
                "Divide the amount by the number of units.",
                f"{format_number(amount, 6)} ÷ {format_number(units, 6)} = {_f(value, 4)}",
            )
        ],
    )


def ratio_to_fraction(part: int, whole: int) -> CalcResult:
    """Writes a ratio of whole numbers as a fraction in lowest terms (part to whole)."""
    if not is_integer(part) or not is_integer(whole) or whole <= 0:
        raise CalculatorInputError("Use whole numbers, with a whole greater than zero")
    part, whole = int(part), int(whole)
    value = format_fraction(rat(part, whole))
    return CalcResult(
        value,
        value,
        [Step("Write the part over the whole and simplify.", f"{part}/{whole} = {value}")],
    )


# ----------------------------------------------------------------------- units, probability

#: Each unit's size in the base unit of its dimension (metre, gram, litre, second).
UNITS: Dict[str, Dict[str, float]] = {
    "length": {
        "mm": 0.001,
        "cm": 0.01,
        "m": 1,
        "km": 1000,
        "in": 0.0254,
        "ft": 0.3048,
        "yd": 0.9144,
        "mi": 1609.344,
    },
    "mass": {"mg": 0.001, "g": 1, "kg": 1000, "oz": 28.349523125, "lb": 453.59237},
    "volume": {
        "ml": 0.001,
        "l": 1,
        "fl oz (US)": 0.0295735295625,
        "cup (US)": 0.2365882365,
        "pint (US)": 0.473176473,
        "quart (US)": 0.946352946,
        "gallon (US)": 3.785411784,
        "gallon (UK)": 4.54609,
    },
    "time": {"s": 1, "min": 60, "h": 3600, "day": 86400, "week": 604800},
}


def _dimension_of(unit: str) -> Optional[str]:
    for dim, table in UNITS.items():
        if unit in table:
            return dim
    return None


def convert_units(value: Number, from_unit: str, to_unit: str) -> CalcResult:
    """Converts between units of length, mass, volume or time (see :data:`UNITS`)."""
    _require_finite(value, "Value")
    dim = _dimension_of(from_unit)
    if dim is None or _dimension_of(to_unit) != dim:
        raise CalculatorInputError(
            f"Cannot convert {from_unit} to {to_unit}; both units must measure the same thing"
        )
    table = UNITS[dim]
    factor = table[from_unit] / table[to_unit]
    result = round_to(value * factor, 8)
    return CalcResult(
        f"{_f(result, 6)} {to_unit}",
        _num(result),
        [
            Step(f"1 {from_unit} = {_f(factor, 8)} {to_unit}."),
            Step(
                "Multiply by the conversion factor.",
                f"{_f(value, 6)} × {_f(factor, 8)} = {_f(result, 6)} {to_unit}",
            ),
        ],
    )


def celsius_to_fahrenheit(c: Number) -> CalcResult:
    _require_finite(c, "Temperature")
    value = round_to((c * 9) / 5 + 32, 6)
    return CalcResult(
        f"{_f(value, 2)} °F",
        _num(value),
        [Step("°F = °C × 9/5 + 32.", f"{_f(c)} × 9/5 + 32 = {_f(value, 2)}")],
    )


def fahrenheit_to_celsius(f: Number) -> CalcResult:
    _require_finite(f, "Temperature")
    value = round_to(((f - 32) * 5) / 9, 6)
    return CalcResult(
        f"{_f(value, 2)} °C",
        _num(value),
        [
            Step(
                "°C = (°F − 32) × 5/9.",
                f"({_f(f)} − 32) × 5/9 = {_f(value, 2)}",
            )
        ],
    )


def simple_probability(favourable: int, total: int) -> CalcResult:
    """Probability of ``favourable`` outcomes out of ``total`` equally likely outcomes."""
    if (
        not is_integer(favourable)
        or not is_integer(total)
        or total <= 0
        or favourable < 0
        or favourable > total
    ):
        raise CalculatorInputError(
            "Use whole numbers with 0 ≤ favourable outcomes ≤ total outcomes, and total > 0"
        )
    favourable, total = int(favourable), int(total)
    fraction = format_fraction(rat(favourable, total))
    decimal = round_to(favourable / total, 6)
    percent = round_to((favourable / total) * 100, 4)
    return CalcResult(
        f"{fraction} = {_f(decimal)} = {_f(percent, 2)}%",
        {"fraction": fraction, "decimal": _num(decimal), "percent": _num(percent)},
        [
            Step(
                "Probability = favourable outcomes ÷ total equally likely outcomes.",
                f"{favourable}/{total} = {fraction}",
            ),
            Step("As a decimal and a percent.", f"{_f(decimal)} = {_f(percent, 2)}%"),
            Step(
                "The probability that it does not happen is 1 minus this.",
                format_fraction(rat(total - favourable, total)),
            ),
        ],
    )


def combinations(n: int, r: int) -> CalcResult:
    """nCr: ways to choose ``r`` items from ``n`` when order does not matter (0 ≤ r ≤ n ≤ 60)."""
    if not is_integer(n) or not is_integer(r) or n < 0 or r < 0 or r > n or n > 60:
        raise CalculatorInputError("Use whole numbers with 0 ≤ r ≤ n ≤ 60")
    n, r = int(n), int(r)
    value = math.comb(n, r)
    return CalcResult(
        format_int(value),
        value,
        [
            Step(
                "nCr = n! ÷ (r! × (n − r)!).",
                f"{n}C{r} = {n}! ÷ ({r}! × {n - r}!) = {format_int(value)}",
            )
        ],
    )


def permutations(n: int, r: int) -> CalcResult:
    """nPr: ways to arrange ``r`` items chosen from ``n`` when order matters (0 ≤ r ≤ n ≤ 20)."""
    if not is_integer(n) or not is_integer(r) or n < 0 or r < 0 or r > n or n > 20:
        raise CalculatorInputError("Use whole numbers with 0 ≤ r ≤ n ≤ 20")
    n, r = int(n), int(r)
    value = math.perm(n, r)
    return CalcResult(
        format_int(value),
        value,
        [
            Step(
                "nPr = n! ÷ (n − r)!.",
                f"{n}P{r} = {n}! ÷ {n - r}! = {format_int(value)}",
            )
        ],
    )


# -------------------------------------------------------------------------- trigonometry


def to_radians(deg: Number) -> float:
    return (deg * math.pi) / 180


def to_degrees(rad: Number) -> float:
    return (rad * 180) / math.pi


def trig_value(ratio: str, angle: Number, unit: str = "deg") -> CalcResult:
    """``sin``, ``cos`` or ``tan`` of an angle in degrees (``unit="deg"``) or radians (``"rad"``)."""
    _require_finite(angle, "Angle")
    if ratio not in ("sin", "cos", "tan"):
        raise CalculatorInputError("The ratio must be sin, cos or tan")
    if unit not in ("deg", "rad"):
        raise CalculatorInputError('The unit must be "deg" or "rad"')
    rad = to_radians(angle) if unit == "deg" else angle
    if ratio == "tan" and abs(math.cos(rad)) < 1e-12:
        raise CalculatorInputError("tan is undefined at this angle")
    raw = math.sin(rad) if ratio == "sin" else math.cos(rad) if ratio == "cos" else math.tan(rad)
    value = round_to(raw, 10)
    steps: List[Step] = []
    if unit == "deg":
        steps.append(
            Step(
                "Convert degrees to radians if your calculator needs it.",
                f"{_f(angle)}° = {_f(rad, 6)} rad",
            )
        )
    steps.append(
        Step(
            f"Evaluate {ratio}.",
            f"{ratio}({_f(angle)}{'°' if unit == 'deg' else ''}) ≈ {_f(value, 4)}",
        )
    )
    return CalcResult(_f(value, 4), _num(value), steps)


def solve_right_triangle(angle_deg: Number, side: str, length: Number) -> CalcResult:
    """Right-triangle solver using SOH-CAH-TOA.

    Give an acute angle in degrees and one known side (``side`` is ``"opposite"``,
    ``"adjacent"`` or ``"hypotenuse"``). Returns the other two sides.
    """
    if not (0 < angle_deg < 90):
        raise CalculatorInputError("The angle must be between 0° and 90°")
    if not (length > 0):
        raise CalculatorInputError("The side length must be greater than zero")
    a = to_radians(angle_deg)
    steps: List[Step] = []
    if side == "hypotenuse":
        hyp = float(length)
        opp = hyp * math.sin(a)
        adj = hyp * math.cos(a)
        steps.append(
            Step(
                "sin = opposite ÷ hypotenuse, so opposite = hypotenuse × sin.",
                f"{_f(hyp)} × sin {_f(angle_deg)}° ≈ {_f(opp)}",
            )
        )
        steps.append(
            Step(
                "cos = adjacent ÷ hypotenuse, so adjacent = hypotenuse × cos.",
                f"{_f(hyp)} × cos {_f(angle_deg)}° ≈ {_f(adj)}",
            )
        )
    elif side == "opposite":
        opp = float(length)
        hyp = opp / math.sin(a)
        adj = opp / math.tan(a)
        steps.append(
            Step(
                "hypotenuse = opposite ÷ sin.",
                f"{_f(opp)} ÷ sin {_f(angle_deg)}° ≈ {_f(hyp)}",
            )
        )
        steps.append(
            Step(
                "adjacent = opposite ÷ tan.",
                f"{_f(opp)} ÷ tan {_f(angle_deg)}° ≈ {_f(adj)}",
            )
        )
    elif side == "adjacent":
        adj = float(length)
        hyp = adj / math.cos(a)
        opp = adj * math.tan(a)
        steps.append(
            Step(
                "hypotenuse = adjacent ÷ cos.",
                f"{_f(adj)} ÷ cos {_f(angle_deg)}° ≈ {_f(hyp)}",
            )
        )
        steps.append(
            Step(
                "opposite = adjacent × tan.",
                f"{_f(adj)} × tan {_f(angle_deg)}° ≈ {_f(opp)}",
            )
        )
    else:
        raise CalculatorInputError('The known side must be "opposite", "adjacent" or "hypotenuse"')
    value = {
        "opposite": round_to(opp, 8),
        "adjacent": round_to(adj, 8),
        "hypotenuse": round_to(hyp, 8),
    }
    return CalcResult(
        f"opposite ≈ {_f(value['opposite'], 2)}, adjacent ≈ {_f(value['adjacent'], 2)}, "
        f"hypotenuse ≈ {_f(value['hypotenuse'], 2)}",
        value,
        steps,
    )


#: The 31 calculators by name (``area`` covers six shapes, ``perimeter`` four, ``volume`` five).
CALCULATORS: Dict[str, Any] = {
    name: globals()[name]
    for name in (
        "simplify_fraction",
        "fraction_calculator",
        "mixed_to_improper",
        "improper_to_mixed",
        "fraction_to_decimal",
        "decimal_to_fraction",
        "solve_linear",
        "solve_system",
        "line_through_points",
        "solve_quadratic",
        "area",
        "perimeter",
        "volume",
        "pythagorean",
        "describe_data",
        "standard_deviation",
        "percent_of",
        "what_percent",
        "percent_change",
        "simplify_ratio",
        "solve_proportion",
        "unit_rate",
        "ratio_to_fraction",
        "convert_units",
        "celsius_to_fahrenheit",
        "fahrenheit_to_celsius",
        "simple_probability",
        "combinations",
        "permutations",
        "trig_value",
        "solve_right_triangle",
    )
}
