"""Fraction topics."""

# ruff: noqa: E501
from __future__ import annotations

from fractions import Fraction
from typing import List

from ..._rng import Random
from .._calc_types import Step
from ..rational import format_fraction, format_mixed, gcd, lcm, rat
from ._define import registrar
from .helpers import choice, fr, mx, numeric, step
from .models import QuestionBody, Topic

TOPICS: List[Topic] = []
topic = registrar(TOPICS)

MINUS = "−"
TIMES = "×"
DIV = "÷"


def proper_fraction(rng: Random, max_den: int, min_den: int = 2) -> Fraction:
    """A proper fraction already in lowest terms, so its denominator is exactly the one drawn."""
    d = rng.int(min_den, max_den)
    top = rng.int(1, d - 1)
    guard = 0
    while gcd(top, d) != 1 and guard < 50:
        top = rng.int(1, d - 1)
        guard += 1
    if gcd(top, d) != 1:
        top = 1
    return rat(top, d)


def fraction_answer(
    prompt: str, value: Fraction, solution: List[Step], form: str = "simplest"
) -> QuestionBody:
    return QuestionBody(
        prompt=prompt,
        answer=format_fraction(value) if form == "improper" else format_mixed(value),
        kind="fraction",
        form=form,
        solution=solution,
        hint="You can type a fraction like 3/4 or a mixed number like 1 1/2.",
    )


def mixed_of(rng: Random, max_den: int) -> Fraction:
    whole = rng.int(1, 4)
    f = proper_fraction(rng, max_den)
    return rat(whole) + f


def _op(sym: str, x: Fraction, y: Fraction, mixed: bool = False) -> str:
    return f"{mx(x) if mixed else fr(x)} {sym} {mx(y) if mixed else fr(y)}"


def _cmp(a: Fraction, b: Fraction) -> int:
    return -1 if a < b else 1 if a > b else 0


@topic("fraction-of-amount", "Fractions of an amount", "fractions", (3, 5),
       "Find a unit or non-unit fraction of a whole number.")
def _fraction_of_amount(rng: Random, d: int) -> QuestionBody:
    den = rng.int(2, 5 if d == 1 else 10)
    num = 1 if d == 1 else rng.int(1, den - 1)
    whole = den * rng.int(2, 15 if d == 3 else 9)
    ans = (whole // den) * num
    sol = [step(f"Find 1/{den} by dividing by {den}.", f"{whole} {DIV} {den} = {whole // den}")]
    if num > 1:
        sol.append(step(f"Multiply by {num}.", f"{whole // den} {TIMES} {num} = {ans}"))
    return numeric(f"What is {num}/{den} of {whole}?", ans, sol)


@topic("equivalent-fractions", "Equivalent fractions", "fractions", (3, 4),
       "Find a missing numerator or denominator to make equivalent fractions.")
def _equivalent_fractions(rng: Random, d: int) -> QuestionBody:
    base = proper_fraction(rng, 6 if d == 1 else 10)
    k = rng.int(2, 9 if d == 3 else 5)
    missing_top = d < 3 or rng.chance(0.5)
    bn, bd = base.numerator, base.denominator
    if missing_top:
        return numeric(f"{bn}/{bd} = __/{bd * k}", bn * k, [
            step(f"The denominator was multiplied by {k} ({bd} {TIMES} {k} = {bd * k})."),
            step("Multiply the numerator by the same number.", f"{bn} {TIMES} {k} = {bn * k}"),
        ])
    return numeric(f"{bn}/{bd} = {bn * k}/__", bd * k, [
        step(f"The numerator was multiplied by {k}."),
        step("Multiply the denominator by the same number.", f"{bd} {TIMES} {k} = {bd * k}"),
    ])


@topic("compare-fractions", "Comparing fractions", "fractions", (3, 5),
       "Compare fractions with like denominators, like numerators or unlike denominators.")
def _compare_fractions(rng: Random, d: int) -> QuestionBody:
    if d == 1:
        den = rng.int(3, 12)
        x = (rng.int(1, den - 1), den)
        y = (rng.int(1, den - 1), den)
    elif d == 2:
        num = rng.int(1, 5)
        x = (num, rng.int(num + 1, 12))
        y = (num, rng.int(num + 1, 12))
    else:
        p = proper_fraction(rng, 12)
        q = proper_fraction(rng, 12)
        guard = 0
        while q.denominator == p.denominator and guard < 20:
            guard += 1
            q = proper_fraction(rng, 12)
        x = (p.numerator, p.denominator)
        y = (q.numerator, q.denominator)
    c = _cmp(rat(x[0], x[1]), rat(y[0], y[1]))
    sym = "<" if c < 0 else ">" if c > 0 else "="
    common = lcm(x[1], y[1])
    if d == 2 and x[1] != y[1]:
        first = step("The numerators are the same, so the fraction with the smaller denominator (bigger pieces) is greater.")
    else:
        first = step(f"Write both with denominator {common}.",
                     f"{x[0] * (common // x[1])}/{common} and {y[0] * (common // y[1])}/{common}")
    return choice(
        f"Which sign makes this true?  {x[0]}/{x[1]} __ {y[0]}/{y[1]}",
        sym, ["<", ">", "="],
        [first, step("Compare.", f"{x[0]}/{x[1]} {sym} {y[0]}/{y[1]}")],
    )


@topic("simplify-fractions", "Simplifying fractions", "fractions", (4, 6),
       "Write fractions in simplest form using the greatest common factor.")
def _simplify_fractions(rng: Random, d: int) -> QuestionBody:
    base = proper_fraction(rng, 6 if d == 1 else 12)
    k = rng.int(2, 12 if d == 3 else 6)
    top = base.numerator * k
    bottom = base.denominator * k
    g = gcd(top, bottom)
    return fraction_answer(f"Write {top}/{bottom} in simplest form.", base, [
        step(f"The greatest common factor of {top} and {bottom} is {g}."),
        step("Divide both by it.", f"{top} {DIV} {g} = {top // g},  {bottom} {DIV} {g} = {bottom // g}"),
    ])


@topic("mixed-improper", "Mixed numbers and improper fractions", "fractions", (4, 5),
       "Convert between mixed numbers and improper fractions.")
def _mixed_improper(rng: Random, d: int) -> QuestionBody:
    value = mixed_of(rng, 5 if d == 1 else 12)
    whole = value.numerator // value.denominator
    rest = value.numerator % value.denominator
    if d == 1 or (d == 3 and rng.chance(0.5)):
        return fraction_answer(
            f"Write {value.numerator}/{value.denominator} as a mixed number.", value,
            [
                step(f"{value.numerator} {DIV} {value.denominator} = {whole} remainder {rest}."),
                step("The remainder goes over the denominator.", format_mixed(value)),
            ],
            "mixed",
        )
    return fraction_answer(
        f"Write {format_mixed(value)} as an improper fraction.", value,
        [
            step("Multiply the whole number by the denominator and add the numerator.",
                 f"{whole} {TIMES} {value.denominator} + {rest} = {value.numerator}"),
            step("Keep the denominator.", f"{value.numerator}/{value.denominator}"),
        ],
        "improper",
    )


@topic("add-subtract-like-fractions", "Adding and subtracting fractions with like denominators", "fractions", (4, 4),
       "Add and subtract fractions that share a denominator.")
def _add_subtract_like(rng: Random, d: int) -> QuestionBody:
    den = rng.int(3, 8 if d == 1 else 12)
    p = rng.int(1, den - 1)
    q = rng.int(1, den - 1 if d == 3 else (den - p - 1 if den - p > 1 else 1))
    subtract = d >= 2 and rng.chance(0.5) and p != q
    x, y = (max(p, q), min(p, q)) if subtract else (p, q)
    top = x - y if subtract else x + y
    value = rat(top, den)
    sym = MINUS if subtract else "+"
    sol = [step(f"The denominators are the same, so {'subtract' if subtract else 'add'} the numerators.",
                f"{x} {sym} {y} = {top}, so {top}/{den}")]
    if gcd(top, den) > 1 or top >= den:
        sol.append(step("Simplify.", format_mixed(value)))
    return fraction_answer(f"{x}/{den} {sym} {y}/{den} = ?", value, sol, "any")


@topic("add-unlike-fractions", "Adding fractions with unlike denominators", "fractions", (5, 6),
       "Add fractions and mixed numbers by finding a common denominator.")
def _add_unlike(rng: Random, d: int) -> QuestionBody:
    if d == 1:
        den = rng.int(2, 6)
        k = rng.int(2, 3)
        x = proper_fraction(rng, den, den)
        y = proper_fraction(rng, den * k, den * k)
    elif d == 2:
        x = proper_fraction(rng, 9)
        y = proper_fraction(rng, 9)
        guard = 0
        while x.denominator == y.denominator and guard < 20:
            guard += 1
            y = proper_fraction(rng, 9)
    else:
        x = mixed_of(rng, 8)
        y = mixed_of(rng, 8)
    value = x + y
    common = lcm(x.denominator, y.denominator)
    as_mixed = f" = {format_mixed(value)}" if value.numerator > value.denominator and value.denominator != 1 else ""
    return fraction_answer(f"{_op('+', x, y, d == 3)} = ?", value, [
        step(f"Use the common denominator {common}.",
             f"{x.numerator * (common // x.denominator)}/{common} + {y.numerator * (common // y.denominator)}/{common}"),
        step("Add the numerators and simplify.", f"{format_fraction(value)}{as_mixed}"),
    ])


@topic("subtract-unlike-fractions", "Subtracting fractions with unlike denominators", "fractions", (5, 6),
       "Subtract fractions and mixed numbers, regrouping when needed.")
def _subtract_unlike(rng: Random, d: int) -> QuestionBody:
    guard = 0
    while True:
        if d == 3:
            x = mixed_of(rng, 8)
            y = mixed_of(rng, 8)
        else:
            x = proper_fraction(rng, 6 if d == 1 else 10)
            y = proper_fraction(rng, 6 if d == 1 else 10)
        # JavaScript `do { } while (cond && guard++ < 50)`: guard only advances while cond holds.
        cond = _cmp(x, y) <= 0 or x.denominator == y.denominator
        if not cond:
            break
        keep_going = guard < 50
        guard += 1
        if not keep_going:
            break
    if _cmp(x, y) <= 0:
        x, y = y + rat(1), x
    value = x - y
    common = lcm(x.denominator, y.denominator)
    return fraction_answer(f"{_op(MINUS, x, y, d == 3)} = ?", value, [
        step(f"Use the common denominator {common}.",
             f"{x.numerator * (common // x.denominator)}/{common} {MINUS} {y.numerator * (common // y.denominator)}/{common}"),
        step("Subtract the numerators and simplify.", format_fraction(value)),
    ])


@topic("multiply-fractions", "Multiplying fractions", "fractions", (5, 6),
       "Multiply fractions by whole numbers, fractions and mixed numbers.")
def _multiply_fractions(rng: Random, d: int) -> QuestionBody:
    x = rat(rng.int(2, 12)) if d == 1 else proper_fraction(rng, 9) if d == 2 else mixed_of(rng, 5)
    y = mixed_of(rng, 5) if d == 3 else proper_fraction(rng, 9)
    value = x * y
    sol: List[Step] = []
    if d == 3:
        sol.append(step("Change the mixed numbers to improper fractions.", f"{fr(x)} {TIMES} {fr(y)}"))
    sol.append(step("Multiply numerators and denominators.",
                    f"({x.numerator} {TIMES} {y.numerator}) / ({x.denominator} {TIMES} {y.denominator}) = {x.numerator * y.numerator}/{x.denominator * y.denominator}"))
    sol.append(step("Simplify.", format_fraction(value)))
    return fraction_answer(f"{_op(TIMES, x, y, d == 3)} = ?", value, sol)


@topic("divide-fractions", "Dividing fractions", "fractions", (5, 7),
       "Divide with unit fractions, fractions and mixed numbers.")
def _divide_fractions(rng: Random, d: int) -> QuestionBody:
    if d == 1:
        if rng.chance(0.5):
            x = rat(rng.int(2, 9))
            y = rat(1, rng.int(2, 8))
        else:
            x = rat(1, rng.int(2, 8))
            y = rat(rng.int(2, 6))
    elif d == 2:
        x = proper_fraction(rng, 9)
        y = proper_fraction(rng, 9)
    else:
        x = mixed_of(rng, 6)
        y = mixed_of(rng, 6)
    value = x / y
    return fraction_answer(f"{_op(DIV, x, y, d == 3)} = ?", value, [
        step("Multiply by the reciprocal of the divisor.", f"{fr(x)} {TIMES} {y.denominator}/{y.numerator}"),
        step("Multiply across and simplify.", format_fraction(value)),
    ])


