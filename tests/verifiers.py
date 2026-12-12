"""Independent verifiers: re-derive the answer to every generated question from its prompt.

Each verifier reads only ``q.prompt`` (and the answer to test) and recomputes the
correct answer with the exact evaluator in ``independent.py`` or with the standard
library (``math``, ``statistics``, ``fractions``). Equations are checked by
substituting the answer back in. None of this code is shared with the library.
"""

from __future__ import annotations

import math
import re
import statistics
from fractions import Fraction
from typing import Callable, Dict

from independent import (
    EvalError,
    clean,
    evaluate,
    mixed_to_expr,
    num,
    parse_poly,
    poly_derivative,
    prime_factors,
)

Verifier = Callable[[object], None]
VERIFIERS: Dict[str, Verifier] = {}


def v(*topic_ids: str) -> Callable[[Verifier], Verifier]:
    def wrap(fn: Verifier) -> Verifier:
        for t in topic_ids:
            VERIFIERS[t] = fn
        return fn

    return wrap


def ans(q) -> Fraction:  # type: ignore[no-untyped-def]
    return num(q.answer)


def expect(q, expected) -> None:  # type: ignore[no-untyped-def]
    got = ans(q)
    assert got == Fraction(expected), f"{q.id}: {q.prompt!r} answer {q.answer!r} != {expected}"


def expect_close(q, expected: float, tol: float) -> None:  # type: ignore[no-untyped-def]
    got = float(ans(q))
    assert abs(got - expected) <= tol, f"{q.id}: {q.prompt!r} answer {got} vs exact {expected}"
    assert q.tolerance is not None and q.tolerance >= tol - 1e-12


def arithmetic(q) -> None:  # type: ignore[no-untyped-def]
    """'a op b = ?' or an equation with a blank (__): evaluate / substitute."""
    p = q.prompt.split("(Write")[0].strip()
    # "a/b" with no spaces is a fraction literal ("2 ÷ 1/3" means 2 ÷ (1/3)); wrap it first
    p = re.sub(r"(?<![\d.])(\d+)/(\d+)", r"(\1/\2)", mixed_to_expr(clean(p)))
    lhs, rhs = p.split("=", 1)
    if "__" in p:
        val = ans(q)
        s = p.replace("__", f"({val})")
        l2, r2 = s.split("=", 1)
        assert evaluate(l2) == evaluate(r2), f"{q.id}: blank {q.answer} does not satisfy {q.prompt}"
    else:
        assert rhs.strip().startswith("?"), q.prompt
        expect(q, evaluate(lhs))


v("add-within-10", "add-within-20", "subtract-within-20", "add-two-digit", "subtract-two-digit",
  "add-subtract-three-digit", "multiplication-facts", "division-facts", "multiply-multi-digit",
  "order-of-operations", "integers", "add-subtract-like-fractions", "add-unlike-fractions",
  "subtract-unlike-fractions", "multiply-fractions", "divide-fractions", "decimal-add-subtract",
  "decimal-multiply-divide")(arithmetic)


@v("count-on")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"What number comes just after (\d+)\?", p):
        expect(q, int(m[1]) + 1)
    elif m := re.match(r"What number comes just before (\d+)\?", p):
        expect(q, int(m[1]) - 1)
    elif m := re.match(r"Start at (\d+) and count on (\d+)\.", p):
        expect(q, int(m[1]) + int(m[2]))
    else:
        raise AssertionError(p)


@v("compare-numbers")
def _(q):  # type: ignore[no-untyped-def]
    m = re.search(r"true\?\s+(\d+) __ (\d+)", q.prompt)
    a, b = int(m[1]), int(m[2])
    assert q.answer == ("<" if a < b else ">" if a > b else "=")


@v("place-value")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"How many (tens|ones) are in the number (\d+)", p):
        digits = m[2]
        expect(q, int(digits[0]) if m[1] == "tens" else int(digits[1]))
        return
    m = re.match(r"What is the value of the digit (\d)( in the (?:\w+ )?\w+ place of| in) ([\d,]+)\?", p)
    d, text = m[1], m[3].replace(",", "")
    values = [int(d) * 10 ** (len(text) - 1 - i) for i, c in enumerate(text) if c == d]
    assert values and ans(q) in [Fraction(x) for x in values], p
    if len(values) > 1:
        # repeated digit: the prompt must name the place, and the answer must match that place
        place = re.match(r" in the ((?:\w+ )?\w+) place of", m[2])[1]
        names = ["ones", "tens", "hundreds", "thousands", "ten thousands", "hundred thousands"]
        assert ans(q) == int(d) * 10 ** names.index(place) and ans(q) in [Fraction(x) for x in values], p
        assert text[len(text) - 1 - names.index(place)] == d
    else:
        assert m[2] == " in", p


@v("rounding")
def _(q):  # type: ignore[no-untyped-def]
    m = re.match(r"Round ([\d,]+) to the nearest ([\d,]+)\.", q.prompt)
    x, to = int(m[1].replace(",", "")), int(m[2].replace(",", ""))
    lower = (x // to) * to
    expected = lower + to if x - lower >= to / 2 else lower
    expect(q, expected)


@v("number-patterns")
def _(q):  # type: ignore[no-untyped-def]
    m = re.match(r"What comes next\?\s+([\d, ]+), __", q.prompt)
    seq = [int(x) for x in m[1].split(",")]
    diffs = {seq[i + 1] - seq[i] for i in range(len(seq) - 1)}
    if len(diffs) == 1:
        expect(q, seq[-1] + diffs.pop())
    else:
        ratios = {Fraction(seq[i + 1], seq[i]) for i in range(len(seq) - 1)}
        assert len(ratios) == 1, f"not a pattern: {seq}"
        expect(q, seq[-1] * ratios.pop())


@v("long-division")
def _(q):  # type: ignore[no-untyped-def]
    m = re.match(r"([\d,]+) ÷ (\d+) = \?", q.prompt)
    a, b = int(m[1].replace(",", "")), int(m[2])
    if q.kind == "text":
        quo, rem = divmod(a, b)
        assert q.answer == f"{quo} R {rem}"
        assert rem != 0
        assert q.accept and f"{quo} remainder {rem}" in q.accept
    else:
        assert a % b == 0
        expect(q, a // b)


@v("factors-multiples")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"Is (\d+) a multiple of (\d+)\?", p):
        assert q.answer == ("Yes" if int(m[1]) % int(m[2]) == 0 else "No")
    elif m := re.match(r"What is the greatest common factor \(GCF\) of (\d+) and (\d+)\?", p):
        a, b = int(m[1]), int(m[2])
        expect(q, max(k for k in range(1, min(a, b) + 1) if a % k == 0 and b % k == 0))
    elif m := re.match(r"What is the least common multiple \(LCM\) of (\d+) and (\d+)\?", p):
        a, b = int(m[1]), int(m[2])
        expect(q, next(k for k in range(max(a, b), a * b + 1) if k % a == 0 and k % b == 0))
    else:
        raise AssertionError(p)


@v("prime-numbers")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"Is (\d+) prime or composite\?", p):
        n = int(m[1])
        prime = n > 1 and all(n % k for k in range(2, n))
        assert q.answer == ("Prime" if prime else "Composite")
    else:
        n = int(re.search(r"largest prime factor of ([\d,]+)", p)[1].replace(",", ""))
        expect(q, max(prime_factors(n)))


@v("exponents")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"Evaluate (\d+)([²³])\.", p):
        expect(q, int(m[1]) ** (2 if m[2] == "²" else 3))
    elif m := re.match(r"Evaluate (\d+)\^(\d+)\.", p):
        expect(q, int(m[1]) ** int(m[2]))
    elif m := re.match(r"x\^(\d+) × x\^(\d+) = x\^n", p):
        expect(q, int(m[1]) + int(m[2]))
    elif m := re.match(r"x\^(\d+) ÷ x\^(\d+) = x\^n", p):
        expect(q, int(m[1]) - int(m[2]))
    elif m := re.match(r"\(x\^(\d+)\)\^(\d+) = x\^n", p):
        expect(q, int(m[1]) * int(m[2]))
    else:
        raise AssertionError(p)


@v("square-roots")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"√(\d+) = \?", p):
        r = int(ans(q))
        assert r * r == int(m[1])
    elif m := re.match(r"∛(\d+) = \?", p):
        r = int(ans(q))
        assert r**3 == int(m[1])
    else:
        m = re.match(r"√(\d+) is between which two whole numbers\?", p)
        x = int(m[1])
        lo, hi = (int(t) for t in q.answer.split(" and "))
        assert hi == lo + 1 and lo * lo < x < hi * hi
        assert sum(1 for c in q.choices if _between(c, x)) == 1


def _between(choice: str, x: int) -> bool:
    lo, hi = (int(t) for t in choice.split(" and "))
    return lo * lo < x < hi * hi


@v("scientific-notation")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"Write ([\d,]+) in scientific notation as ([\d.]+) × 10\^n", p):
        value, mant = Fraction(m[1].replace(",", "")), Fraction(m[2])
        assert 1 <= mant < 10 and mant * 10 ** int(ans(q)) == value
    elif m := re.match(r"Write (0\.\d+) in scientific notation as ([\d.]+) × 10\^n", p):
        value, mant = Fraction(m[1]), Fraction(m[2])
        assert 1 <= mant < 10 and mant * Fraction(10) ** int(ans(q)) == value
    else:
        m = re.match(r"\((\d+) × 10\^(\d+)\) × \((\d+) × 10\^(\d+)\) = (\d+) × 10\^n", p)
        a, e1, b, e2, c = (int(t) for t in m.groups())
        assert c == a * b and 10 ** (e1 + e2) * a * b == c * 10 ** int(ans(q))


@v("fraction-of-amount")
def _(q):  # type: ignore[no-untyped-def]
    m = re.match(r"What is (\d+)/(\d+) of (\d+)\?", q.prompt)
    expect(q, Fraction(int(m[1]), int(m[2])) * int(m[3]))
    assert ans(q).denominator == 1


@v("equivalent-fractions")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"(\d+)/(\d+) = __/(\d+)", p):
        assert Fraction(int(m[1]), int(m[2])) == Fraction(int(ans(q)), int(m[3]))
    else:
        m = re.match(r"(\d+)/(\d+) = (\d+)/__", p)
        assert Fraction(int(m[1]), int(m[2])) == Fraction(int(m[3]), int(ans(q)))


@v("compare-fractions")
def _(q):  # type: ignore[no-untyped-def]
    m = re.search(r"true\?\s+(\d+)/(\d+) __ (\d+)/(\d+)", q.prompt)
    a, b = Fraction(int(m[1]), int(m[2])), Fraction(int(m[3]), int(m[4]))
    assert q.answer == ("<" if a < b else ">" if a > b else "=")


def _assert_simplest_fraction_text(text: str) -> None:
    if re.fullmatch(r"-?\d+", text):
        return
    m = re.fullmatch(r"(-?\d+)(?: (\d+))?/(\d+)", text)
    assert m, text
    n, d = (int(m[2]) if m[2] else abs(int(m[1]))), int(m[3])
    assert math.gcd(n, d) == 1, f"not simplest: {text}"


@v("simplify-fractions")
def _(q):  # type: ignore[no-untyped-def]
    m = re.match(r"Write (\d+)/(\d+) in simplest form\.", q.prompt)
    expect(q, Fraction(int(m[1]), int(m[2])))
    _assert_simplest_fraction_text(q.answer)
    assert math.gcd(int(m[1]), int(m[2])) > 1, "prompt is already simplest"


@v("mixed-improper")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"Write (\d+)/(\d+) as a mixed number\.", p):
        n, d = int(m[1]), int(m[2])
        assert q.answer == (f"{n // d} {n % d}/{d}" if n % d else str(n // d))
        assert n % d == 0 or math.gcd(n % d, d) == 1
    else:
        m = re.match(r"Write (\d+)(?: (\d+)/(\d+))? as an improper fraction\.", p)
        w, n, d = int(m[1]), int(m[2] or 0), int(m[3] or 1)
        assert Fraction(w * d + n, d) == num(q.answer)
        assert re.fullmatch(r"\d+(/\d+)?", q.answer)


@v("decimal-place-value")
def _(q):  # type: ignore[no-untyped-def]
    m = re.match(r"What digit is in the (tenths|hundredths|thousandths) place of (\d+)\.(\d+)\?", q.prompt)
    idx = ["tenths", "hundredths", "thousandths"].index(m[1])
    expect(q, int(m[3][idx]))


@v("fraction-decimal-percent")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"Write (\d+)/(\d+) as a decimal\.", p):
        expect(q, Fraction(int(m[1]), int(m[2])))
    elif m := re.match(r"Write ([\d.]+) as a percentage\.", p):
        expect(q, Fraction(m[1]) * 100)
        assert q.answer.endswith("%") and q.accept == [q.answer[:-1]]
    else:
        m = re.match(r"Write ([\d.]+)% as a fraction in simplest form\.", p)
        expect(q, Fraction(m[1]) / 100)
        _assert_simplest_fraction_text(q.answer)


@v("percent-of-number")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"What is (\d+)% of (\d+)\?", p):
        expect(q, Fraction(int(m[1]), 100) * int(m[2]))
    else:
        m = re.match(r"A jacket costs \$(\d+)\. It is (\d+)% off\.", p)
        price = int(m[1])
        expect(q, price - Fraction(int(m[2]), 100) * price)


@v("percent-change")
def _(q):  # type: ignore[no-untyped-def]
    m = re.match(r"A value changes from (\d+) to ([\d.]+)\. What is the percentage (increase|decrease)\?", q.prompt)
    a, b = Fraction(m[1]), Fraction(m[2])
    assert (b > a) == (m[3] == "increase")
    assert abs(b - a) / a * 100 == num(q.answer)


@v("ratios")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"Write the ratio (\d+):(\d+) in simplest form\.", p):
        a, b = int(m[1]), int(m[2])
        g = math.gcd(a, b)
        assert q.answer == f"{a // g}:{b // g}"
    else:
        m = re.match(r"Share (\d+) in the ratio (\d+):(\d+)\. How much is the first share\?", p)
        total, a, b = int(m[1]), int(m[2]), int(m[3])
        expect(q, Fraction(total * a, a + b))
        assert total % (a + b) == 0


@v("unit-rate")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    nums = [num(x) for x in re.findall(r"[\d,]+\.?\d*", p.split("?")[0])]
    if p.startswith(("A car", "A printer", "A cyclist")):
        amount, units = nums[0], nums[1]
    else:  # "{b} notebooks cost {a} dollars."
        units, amount = nums[0], nums[1]
    expect(q, amount / units)


@v("proportions")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"Solve for x:\s+(\d+)/(\d+) = x/(\d+)", p):
        x = ans(q)
        assert Fraction(int(m[1]), int(m[2])) == x / int(m[3])
    elif m := re.match(r"Solve for x:\s+(\d+)/(\d+) = (\d+)/x", p):
        x = ans(q)
        assert Fraction(int(m[1]), int(m[2])) == Fraction(int(m[3])) / x
    else:
        m = re.match(r"A recipe uses (\d+) cups of flour for (\d+) muffins\. How many cups are needed for (\d+) muffins\?", p)
        expect(q, Fraction(int(m[1]) * int(m[3]), int(m[2])))


@v("simple-interest")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"Find the simple interest on \$(\d+) at ([\d.]+)% per year for (\d+) years?, in dollars\.", p):
        expect(q, Fraction(int(m[1])) * Fraction(m[2]) / 100 * int(m[3]))
    else:
        m = re.match(r"\$(\d+) is invested at ([\d.]+)% simple interest per year for (\d+) years\.", p)
        principal = Fraction(int(m[1]))
        expect(q, principal + principal * Fraction(m[2]) / 100 * int(m[3]))


def _parse_clock(text: str) -> int:
    m = re.fullmatch(r"(\d+):(\d\d) (AM|PM)", text)
    h = int(m[1]) % 12 + (12 if m[3] == "PM" else 0)
    return h * 60 + int(m[2])


@v("elapsed-time")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"A film starts at (\S+ [AP]M) and ends at (\S+ [AP]M)\.", p):
        diff = (_parse_clock(m[2]) - _parse_clock(m[1])) % 1440
        expect(q, diff)
    else:
        m = re.match(r"A lesson starts at (\S+ [AP]M) and lasts (?:(\d+) hours? ?)?(?:(\d+) minutes)?\. What time", p)
        dur = int(m[2] or 0) * 60 + int(m[3] or 0)
        end = (_parse_clock(m[1]) + dur) % 1440
        h24, mi = divmod(end, 60)
        assert q.answer == f"{(h24 % 12) or 12}:{mi:02d} {'AM' if h24 < 12 else 'PM'}"
        assert q.kind == "time"


_UNITS = {("m", "cm"): 100, ("km", "m"): 1000, ("kg", "g"): 1000, ("L", "mL"): 1000, ("cm", "mm"): 10,
          ("ft", "in"): 12, ("yd", "ft"): 3, ("lb", "oz"): 16, ("gal", "qt"): 4, ("hours", "minutes"): 60}


@v("unit-conversion")
def _(q):  # type: ignore[no-untyped-def]
    m = re.match(r"([\d.,]+) (\w+) = __ (\w+)", q.prompt)
    value, a, b = num(m[1]), m[2], m[3]
    if (a, b) in _UNITS:
        expect(q, value * _UNITS[(a, b)])
    else:
        expect(q, value / _UNITS[(b, a)])


@v("perimeter")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"A rectangle is (\d+) cm long and (\d+) cm wide", p):
        expect(q, 2 * (int(m[1]) + int(m[2])))
    elif m := re.match(r"A (pentagon|hexagon) has sides ([\d m,]+)\. What", p):
        sides = [int(x) for x in re.findall(r"\d+", m[2])]
        assert len(sides) == (5 if m[1] == "pentagon" else 6)
        expect(q, sum(sides))
    else:
        m = re.match(r"A rectangle has a perimeter of (\d+) cm and a length of (\d+) cm", p)
        expect(q, Fraction(int(m[1]), 2) - int(m[2]))


@v("area-rectangles")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"What is the area of a rectangle (\d+) m by (\d+) m", p):
        expect(q, int(m[1]) * int(m[2]))
    elif m := re.match(r"A rectangle has an area of (\d+) cm² and a width of (\d+) cm", p):
        expect(q, Fraction(int(m[1]), int(m[2])))
        assert int(m[1]) % int(m[2]) == 0
    else:
        m = re.match(r"An L-shaped room is a (\d+) m by (\d+) m rectangle with a (\d+) m by (\d+) m", p)
        a, b, c, d = (int(x) for x in m.groups())
        assert c < a and d < b
        expect(q, a * b - c * d)


@v("area-triangles-parallelograms")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"A parallelogram has base (\d+) cm and height (\d+) cm", p):
        expect(q, int(m[1]) * int(m[2]))
    elif m := re.match(r"A triangle has base (\d+) cm and height (\d+) cm", p):
        expect(q, Fraction(int(m[1]) * int(m[2]), 2))
    else:
        m = re.match(r"A trapezoid has parallel sides (\d+) cm and (\d+) cm and height (\d+) cm", p)
        expect(q, Fraction((int(m[1]) + int(m[2])) * int(m[3]), 2))


@v("circles")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    pi = Fraction("3.14")
    if m := re.search(r"circumference of a circle with radius (\d+) cm", p):
        expect_close(q, float(2 * pi * int(m[1])), 0.01)
    elif m := re.search(r"area of a circle with radius (\d+) cm", p):
        expect_close(q, float(pi * int(m[1]) ** 2), 0.01)
    else:
        m = re.search(r"diameter of (\d+) ft", p)
        r = Fraction(int(m[1]), 2)
        expect_close(q, float(pi * r * r), 0.01)


@v("volume")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"A box is (\d+) cm long, (\d+) cm wide and (\d+) cm high", p):
        expect(q, int(m[1]) * int(m[2]) * int(m[3]))
    elif m := re.match(r"A box has a volume of (\d+) cm³\. It is (\d+) cm long and (\d+) cm wide", p):
        assert int(m[1]) % (int(m[2]) * int(m[3])) == 0
        expect(q, Fraction(int(m[1]), int(m[2]) * int(m[3])))
    else:
        m = re.search(r"cylinder with radius (\d+) cm and height (\d+) cm", p)
        expect_close(q, float(Fraction("3.14") * int(m[1]) ** 2 * int(m[2])), 0.01)


@v("pythagorean-theorem")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"A right triangle has legs (\d+) (?:cm|m) and (\d+) (?:cm|m)\.", p):
        h = math.sqrt(int(m[1]) ** 2 + int(m[2]) ** 2)
        if q.tolerance is not None:
            assert abs(float(ans(q)) - h) <= 0.05
        else:
            assert h == int(h)
            expect(q, int(h))
    else:
        m = re.match(r"A right triangle has hypotenuse (\d+) cm and one leg (\d+) cm", p)
        leg = math.isqrt(int(m[1]) ** 2 - int(m[2]) ** 2)
        assert leg * leg == int(m[1]) ** 2 - int(m[2]) ** 2
        expect(q, leg)


@v("angles")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"Two angles are (complementary|supplementary)\. One is (\d+)°", p):
        expect(q, (90 if m[1] == "complementary" else 180) - int(m[2]))
    elif m := re.match(r"Two angles of a triangle are (\d+)° and (\d+)°", p):
        expect(q, 180 - int(m[1]) - int(m[2]))
        assert ans(q) > 0
    else:
        m = re.match(r"Two vertical angles measure \((\d+)x \+ (\d+)\)° and (\d+)°\. What is x\?", p)
        k, c, total = int(m[1]), int(m[2]), int(m[3])
        assert k * ans(q) + c == total


@v("distance-midpoint")
def _(q):  # type: ignore[no-untyped-def]
    p = clean(q.prompt)
    nums = [int(x) for x in re.findall(r"-?\d+", p)]
    x1, y1, x2, y2 = nums
    if p.startswith("What is the midpoint"):
        assert q.kind == "pair"
        expect_pair = (Fraction(x1 + x2, 2), Fraction(y1 + y2, 2))
        got = [Fraction(t) for t in re.findall(r"-?\d+", clean(q.answer))]
        assert tuple(got) == expect_pair
    else:
        d2 = (x2 - x1) ** 2 + (y2 - y1) ** 2
        r = math.isqrt(d2)
        assert r * r == d2
        expect(q, r)


@v("mean-median-mode-range")
def _(q):  # type: ignore[no-untyped-def]
    m = re.match(r"Find the (mean|median|mode|range) of: ([\d, ]+)$", q.prompt)
    data = [int(x) for x in m[2].split(",")]
    kind = m[1]
    if kind == "mean":
        expect(q, Fraction(sum(data), len(data)))
        assert sum(data) % len(data) == 0
    elif kind == "median":
        expect(q, Fraction(statistics.median(data)).limit_denominator(2))
    elif kind == "range":
        expect(q, max(data) - min(data))
    else:
        modes = statistics.multimode(data)
        assert len(modes) == 1, f"ambiguous mode in {q.prompt}"
        expect(q, modes[0])


@v("probability")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    m = re.match(r"A bag has ([\w ,]+) marbles\.", p)
    counts = {}
    for part in m[1].split(", "):
        c, colour = part.split(" ")
        counts[colour] = int(c)
    total = sum(counts.values())
    colour = re.search(r"probability (?:it is|both are) (\w+)", p)[1]
    if "put back" in p:
        expected = Fraction(counts[colour], total) ** 2
    else:
        expected = Fraction(counts[colour], total)
    assert num(q.answer) == expected
    _assert_simplest_fraction_text(q.answer)


_SIDES = {"triangle": 3, "square": 4, "rectangle": 4, "pentagon": 5, "hexagon": 6, "octagon": 8}


@v("shapes-properties")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"How many sides do a (\w+) and a (\w+) have altogether\?", p):
        expect(q, _SIDES[m[1]] + _SIDES[m[2]])
    else:
        m = re.match(r"How many (?:corners \(vertices\)|sides) does a (\w+) have\?", p)
        expect(q, _SIDES[m[1]])


@v("money")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"A pencil costs (\d+) dollars and a ruler costs (\d+) dollars", p):
        expect(q, int(m[1]) + int(m[2]))
    else:
        m = re.match(r"Something costs \$([\d.]+)\. You pay with \$([\d.]+)\.", p)
        cost, paid = Fraction(m[1]), Fraction(m[2])
        assert paid > cost
        expect(q, paid - cost)
        assert q.accept == [f"${float(paid - cost):.2f}"]


@v("evaluate-expressions")
def _(q):  # type: ignore[no-untyped-def]
    m = re.match(r"Find the value of (.+) when x = (.+)\.$", q.prompt)
    expect(q, evaluate(m[1], {"x": num(m[2])}))


def _solve_by_substitution(q, lhs_rhs: str) -> None:  # type: ignore[no-untyped-def]
    lhs, rhs = lhs_rhs.split("=", 1)
    x = ans(q)
    assert evaluate(lhs, {"x": x}) == evaluate(rhs, {"x": x}), f"{q.id}: x={x} fails {q.prompt}"
    # uniqueness for linear equations: the two sides must differ at x+1
    assert evaluate(lhs, {"x": x + 1}) != evaluate(rhs, {"x": x + 1}), f"{q.id}: not unique"


@v("one-step-equations", "two-step-equations", "multi-step-equations")
def _(q):  # type: ignore[no-untyped-def]
    _solve_by_substitution(q, q.prompt.split("Solve:", 1)[1])


@v("inequalities")
def _(q):  # type: ignore[no-untyped-def]
    m = re.match(r"Solve: (.+?) ([<>≤≥]) (.+)$", q.prompt)
    lhs, op, rhs = m[1], m[2], evaluate(m[3])
    got = re.match(r"x (<=|>=|<|>) (-?\d+)$", q.answer)
    bound = Fraction(int(got[2]))
    gop = got[1]

    def holds(x: Fraction) -> bool:
        a = evaluate(lhs, {"x": x})
        return {"<": a < rhs, ">": a > rhs, "≤": a <= rhs, "≥": a >= rhs}[op]

    def answer_holds(x: Fraction) -> bool:
        return {"<": x < bound, ">": x > bound, "<=": x <= bound, ">=": x >= bound}[gop]

    for x in [bound + k for k in (-3, -1, 0, 1, 3)] + [bound - Fraction(1, 2), bound + Fraction(1, 2)]:
        assert holds(x) == answer_holds(x), f"{q.id}: x={x} {q.prompt} vs {q.answer}"


@v("linear-functions")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"f\(x\) = (.+)\. Find f\((.+)\)\.$", p):
        expect(q, evaluate(m[1], {"x": num(m[2])}))
    elif m := re.match(r"f\(x\) = (.+)\. For which x is f\(x\) = (.+)\?$", p):
        assert evaluate(m[1], {"x": ans(q)}) == num(m[2])
    else:
        m = re.match(r"A line passes through \((.+?), (.+?)\) and \((.+?), (.+?)\)\. What is its y-intercept\?", p)
        x1, y1, x2, y2 = (num(t) for t in m.groups())
        slope = (y2 - y1) / (x2 - x1)
        expect(q, y1 - slope * x1)


@v("slope")
def _(q):  # type: ignore[no-untyped-def]
    m = re.match(r"What is the slope of the line through \((.+?), (.+?)\) and \((.+?), (.+?)\)\?", q.prompt)
    x1, y1, x2, y2 = (num(t) for t in m.groups())
    expect(q, (y2 - y1) / (x2 - x1))
    _assert_simplest_fraction_text(q.answer)


@v("systems-of-equations")
def _(q):  # type: ignore[no-untyped-def]
    m = re.match(r"Solve the system:\s+(.+?)\s{2}and\s{2}(.+)$", q.prompt)
    got = re.match(r"x = (-?\d+), y = (-?\d+)$", q.answer)
    env = {"x": Fraction(int(got[1])), "y": Fraction(int(got[2]))}
    for eq in (m[1], m[2]):
        lhs, rhs = eq.split("=", 1)
        assert evaluate(lhs, env) == evaluate(rhs, env), f"{q.id}: {eq}"
    # unique solution: determinant non-zero (coefficients read from the equations by differencing)
    def coeffs(eq: str):  # type: ignore[no-untyped-def]
        lhs = eq.split("=", 1)[0]
        base = evaluate(lhs, {"x": Fraction(0), "y": Fraction(0)})
        a = evaluate(lhs, {"x": Fraction(1), "y": Fraction(0)}) - base
        b = evaluate(lhs, {"x": Fraction(0), "y": Fraction(1)}) - base
        return a, b

    (a1, b1), (a2, b2) = coeffs(m[1]), coeffs(m[2])
    assert a1 * b2 - a2 * b1 != 0


def _poly_eval(poly, x: Fraction) -> Fraction:  # type: ignore[no-untyped-def]
    return sum((c * x**p for p, c in poly.items()), Fraction(0))


@v("expand-binomials")
def _(q):  # type: ignore[no-untyped-def]
    text = q.prompt.split("Expand:", 1)[1].strip()
    answer = parse_poly(q.answer)
    for x in (Fraction(k, 2) for k in range(-8, 9)):
        assert evaluate(text, {"x": x}) == _poly_eval(answer, x), f"{q.id}: {text} vs {q.answer}"
    # fully expanded: no brackets in the answer
    assert "(" not in q.answer


@v("factor-quadratics")
def _(q):  # type: ignore[no-untyped-def]
    text = q.prompt.split("Factor completely:", 1)[1].strip()
    poly = parse_poly(text)
    for x in (Fraction(k, 2) for k in range(-8, 9)):
        assert evaluate(q.answer, {"x": x}) == _poly_eval(poly, x), f"{q.id}: {text} vs {q.answer}"
    assert q.form == "factored" and q.answer.count("(") + q.answer.count("x") >= 2


@v("quadratic-equations")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"How many real solutions does (.+) = 0 have\?", p):
        poly = parse_poly(m[1])
        b, c = poly.get(1, Fraction(0)), poly.get(0, Fraction(0))
        assert poly[2] == 1
        disc = b * b - 4 * c
        assert q.answer == ("2" if disc > 0 else "1" if disc == 0 else "0")
    else:
        poly = parse_poly(re.match(r"Solve: (.+) = 0$", p)[1])
        roots = sorted({Fraction(int(x)) for x in re.findall(r"-?\d+", clean(q.answer))})
        for r in roots:
            assert _poly_eval(poly, r) == 0, f"{q.id}: x={r} is not a root of {p}"
        # no integer root is missing
        found = {Fraction(k) for k in range(-100, 101) if _poly_eval(poly, Fraction(k)) == 0}
        assert found == set(roots), f"{q.id}: roots {found} vs {roots}"


@v("sequences")
def _(q):  # type: ignore[no-untyped-def]
    m = re.match(r"What is term number (\d+) of the (?:geometric )?sequence (.+), …\?", q.prompt)
    k = int(m[1])
    seq = [num(t) for t in m[2].split(", ")]
    if "geometric" in q.prompt:
        r = seq[1] / seq[0]
        assert all(seq[i + 1] == seq[i] * r for i in range(len(seq) - 1))
        expect(q, seq[0] * r ** (k - 1))
    else:
        d = seq[1] - seq[0]
        assert all(seq[i + 1] - seq[i] == d for i in range(len(seq) - 1))
        expect(q, seq[0] + (k - 1) * d)


@v("right-triangle-trig")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"In a right triangle, the hypotenuse is (\d+) cm and one acute angle is (\d+)°", p):
        expect_close(q, int(m[1]) * math.sin(math.radians(int(m[2]))), 0.05)
    elif m := re.match(r"In a right triangle, the side adjacent to a (\d+)° angle is (\d+) m", p):
        expect_close(q, int(m[2]) * math.tan(math.radians(int(m[1]))), 0.05)
    else:
        m = re.match(r"A right triangle has legs (\d+) cm \(opposite angle θ\) and (\d+) cm", p)
        expect_close(q, math.degrees(math.atan2(int(m[1]), int(m[2]))), 0.05)


@v("logarithms")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"Evaluate log base (\d+) of ([\d,]+)\.", p):
        assert int(m[1]) ** int(ans(q)) == int(m[2].replace(",", ""))
    elif m := re.match(r"Solve for x: (\d+)\^x = ([\d,]+)", p):
        assert int(m[1]) ** int(ans(q)) == int(m[2].replace(",", ""))
    else:
        m = re.match(r"Simplify: log₂\((\d+)\) \+ log₂\((\d+)\)", p)
        assert 2 ** int(ans(q)) == int(m[1]) * int(m[2])


@v("derivatives-power-rule")
def _(q):  # type: ignore[no-untyped-def]
    f = parse_poly(q.prompt.split("f(x) =", 1)[1])
    expected = poly_derivative(f)
    got = parse_poly(q.answer)
    assert got == expected, f"{q.id}: {q.prompt} -> {q.answer}"


@v("counting-principles")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"You have (\d+) shirts and (\d+) pairs of trousers", p):
        expect(q, int(m[1]) * int(m[2]))
    elif m := re.match(r"(\d+) runners are in a race\. In how many different ways can the top (\d+) places", p):
        expect(q, math.perm(int(m[1]), int(m[2])))
    else:
        m = re.match(r"How many different groups of (\d+) students can be chosen from (\d+) students\?", p)
        expect(q, math.comb(int(m[2]), int(m[1])))


@v("exponential-growth")
def _(q):  # type: ignore[no-untyped-def]
    p = q.prompt
    if m := re.match(r"Does y = (\d+)\(([\d.]+)\)\^t show exponential growth or decay\?", p):
        assert q.answer == ("Growth" if Fraction(m[2]) > 1 else "Decay")
    else:
        m = re.match(r"A population of (\d+) (grows|shrinks) by (\d+)% each year\. What is it after (\d+) years\?", p)
        a, r, t = int(m[1]), Fraction(int(m[3]), 100), int(m[4])
        factor = 1 + r if m[2] == "grows" else 1 - r
        exact = a * factor**t
        assert abs(ans(q) - exact) <= Fraction(1, 100), f"{q.id}: {ans(q)} vs {float(exact)}"


def verify(q) -> None:  # type: ignore[no-untyped-def]
    VERIFIERS[q.topic](q)


__all__ = ["VERIFIERS", "verify", "EvalError"]
