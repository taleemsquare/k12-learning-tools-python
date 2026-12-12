"""Advanced topics: trigonometry, logarithms, calculus, counting, exponential models."""

# ruff: noqa: E501
from __future__ import annotations

import math
import re
from typing import List

from ..._rng import Random
from ..fmt import format_number, round_to
from ._define import registrar
from .helpers import choice, numeric, step
from .models import QuestionBody, Topic

TOPICS: List[Topic] = []
topic = registrar(TOPICS)

MINUS = "−"
TIMES = "×"
DIV = "÷"


def poly_text(coefs: List[int]) -> str:
    """``6x^2 - 4x + 5`` from coefficients (highest power first)."""
    deg = len(coefs) - 1
    parts: List[str] = []
    for i, c in enumerate(coefs):
        if c == 0:
            continue
        p = deg - i
        ab = abs(c)
        if p == 0:
            body = f"{ab}"
        else:
            body = f"{'' if ab == 1 else ab}x{f'^{p}' if p > 1 else ''}"
        if not parts:
            parts.append(f"-{body}" if c < 0 else body)
        else:
            parts.append(f"{'-' if c < 0 else '+'} {body}")
    return " ".join(parts) if parts else "0"


def pretty(s: str) -> str:
    out = s.replace("^2", "²").replace("^3", "³").replace("^4", "⁴")
    return re.sub(r"(^|\s)-", lambda m: m.group(1) + MINUS, out)


@topic("right-triangle-trig", "Right-triangle trigonometry", "trigonometry", (9, 11),
       "Use sine, cosine and tangent to find sides and angles of right triangles.")
def _right_triangle_trig(rng: Random, d: int) -> QuestionBody:
    angle = rng.pick([20, 25, 30, 35, 40, 50, 55, 60, 65, 70])
    rad = (angle * math.pi) / 180
    length = rng.int(4, 20)
    if d == 1:
        opp = round_to(length * math.sin(rad), 1)
        return numeric(
            f"In a right triangle, the hypotenuse is {length} cm and one acute angle is {angle}°. Find the side opposite that angle, to 1 decimal place.",
            opp, [step("sin θ = opposite ÷ hypotenuse, so opposite = hypotenuse × sin θ.",
                       f"{length} {TIMES} sin {angle}° ≈ {format_number(opp, 1)}")], tolerance=0.05)
    if d == 2:
        opp = round_to(length * math.tan(rad), 1)
        return numeric(
            f"In a right triangle, the side adjacent to a {angle}° angle is {length} m. Find the opposite side, to 1 decimal place.",
            opp, [step("tan θ = opposite ÷ adjacent, so opposite = adjacent × tan θ.",
                       f"{length} {TIMES} tan {angle}° ≈ {format_number(opp, 1)}")], tolerance=0.05)
    adj = rng.int(3, 15)
    opp = rng.int(3, 15)
    theta = round_to((math.atan(opp / adj) * 180) / math.pi, 1)
    return numeric(
        f"A right triangle has legs {opp} cm (opposite angle θ) and {adj} cm (adjacent to θ). Find θ in degrees, to 1 decimal place.",
        theta, [
            step("tan θ = opposite ÷ adjacent.", f"tan θ = {opp}/{adj}"),
            step("Use the inverse tangent.", f"θ = tan⁻¹({opp}/{adj}) ≈ {format_number(theta, 1)}°"),
        ], tolerance=0.05)


@topic("logarithms", "Logarithms", "functions-and-sequences", (10, 12),
       "Evaluate logarithms and solve simple exponential equations.")
def _logarithms(rng: Random, d: int) -> QuestionBody:
    base = rng.pick([2, 3, 5, 10])
    k = rng.int(2 if base == 2 else 1, 8 if base == 2 else 6 if base == 10 else 4)
    if d == 1:
        return numeric(f"Evaluate log base {base} of {format_number(base**k, 0)}.", k, [
            step(f"Ask: {base} to what power gives {format_number(base**k, 0)}?",
                 f"{base}^{k} = {format_number(base**k, 0)}"),
        ])
    if d == 2:
        return numeric(f"Solve for x: {base}^x = {format_number(base**k, 0)}", k, [
            step("Write both sides as powers of the same base and compare exponents.",
                 f"{base}^x = {base}^{k}, so x = {k}"),
        ], variable="x")
    p = rng.int(2, 6)
    q = rng.int(2, 6)
    return numeric(f"Simplify: log₂({2**p}) + log₂({2**q})", p + q, [
        step("log a + log b = log(ab), or evaluate each term.", f"{p} + {q} = {p + q}"),
    ])


@topic("derivatives-power-rule", "Derivatives with the power rule", "calculus", (11, 12),
       "Differentiate polynomials using the power rule.")
def _derivatives(rng: Random, d: int) -> QuestionBody:
    deg = 2 if d == 1 else 3 if d == 2 else 4
    coefs = [rng.non_zero(-6, 6) if i == 0 else rng.int(-9, 9) for i in range(deg + 1)]
    deriv = [c * (deg - i) for i, c in enumerate(coefs[:-1])]
    f = poly_text(coefs)
    fp = poly_text(deriv)
    return QuestionBody(
        prompt=f"Find f′(x) if f(x) = {pretty(f)}",
        answer=fp,
        kind="expression",
        solution=[
            step("Power rule: the derivative of axⁿ is n·a·xⁿ⁻¹, and constants have derivative 0."),
            step("Differentiate each term.", f"f′(x) = {pretty(fp)}"),
        ],
        hint="Use ^ for powers, e.g. 6x^2 - 4x + 1.",
    )


@topic("counting-principles", "Permutations and combinations", "statistics-and-probability", (10, 12),
       "Count arrangements and selections with the multiplication principle, nPr and nCr.")
def _counting_principles(rng: Random, d: int) -> QuestionBody:
    if d == 1:
        shirts = rng.int(2, 6)
        trousers = rng.int(2, 5)
        return numeric(
            f"You have {shirts} shirts and {trousers} pairs of trousers. How many different outfits of one shirt and one pair of trousers can you make?",
            shirts * trousers, [
                step("Multiply the number of choices for each part.", f"{shirts} {TIMES} {trousers} = {shirts * trousers}"),
            ])
    total = rng.int(5, 10)
    r = rng.int(2, 4)
    perm = 1
    for i in range(r):
        perm *= total - i
    fact = 1
    for i in range(2, r + 1):
        fact *= i
    if d == 2:
        ordinal = ["", "", "2nd", "3rd", "4th"][r]
        chain = f" {TIMES} ".join(str(total - i) for i in range(r))
        return numeric(
            f"{total} runners are in a race. In how many different ways can the top {r} places (1st to {ordinal}) be filled?",
            perm, [step("Order matters, so use permutations.", f"{total}P{r} = {chain} = {perm}")])
    return numeric(
        f"How many different groups of {r} students can be chosen from {total} students?", perm // fact, [
            step("Order does not matter, so use combinations.",
                 f"{total}C{r} = {total}P{r} {DIV} {r}! = {perm} {DIV} {fact} = {perm // fact}"),
        ])


@topic("exponential-growth", "Exponential growth and decay", "functions-and-sequences", (9, 12),
       "Model repeated percentage change with y = a(1 ± r)ᵗ.")
def _exponential_growth(rng: Random, d: int) -> QuestionBody:
    a = rng.pick([100, 200, 500, 1000, 2000])
    r = rng.pick([5, 10, 20, 25, 50])
    t = rng.int(2, 3 if d == 1 else 5)
    growth = d != 2 or rng.chance(0.5)
    factor = 1 + r / 100 if growth else 1 - r / 100
    value = round_to(a * factor**t, 2)
    if d == 3:
        return choice(
            f"Does y = {a}({format_number(factor, 2)})^t show exponential growth or decay?",
            "Growth" if growth else "Decay", ["Growth", "Decay"], [
                step("The growth factor is greater than 1, so the quantity grows." if growth
                     else "The factor is between 0 and 1, so the quantity decays."),
            ])
    return numeric(
        f"A population of {a} {'grows' if growth else 'shrinks'} by {r}% each year. What is it after {t} years? (Round to 2 decimal places.)",
        value, [
            step(f"Each year multiply by {format_number(factor, 2)}.", f"{a} {TIMES} {format_number(factor, 2)}^{t}"),
            step("Evaluate.", format_number(value, 2)),
        ], tolerance=0.01)


