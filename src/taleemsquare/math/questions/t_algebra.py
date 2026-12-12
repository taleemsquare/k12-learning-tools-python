"""Algebra and functions topics."""

# ruff: noqa: E501
from __future__ import annotations

from typing import List

from ..._rng import Random
from ..rational import format_fraction, rat
from ._define import registrar
from .helpers import choice, n, numeric, pn, step
from .models import QuestionBody, Topic

TOPICS: List[Topic] = []
topic = registrar(TOPICS)

MINUS = "−"
TIMES = "×"
DIV = "÷"


def lin(coef: int, constant: int, v: str = "x") -> str:
    """``3x + 5``, ``x − 4`` or ``−2x + 1`` for prompts."""
    c = v if coef == 1 else f"{MINUS}{v}" if coef == -1 else f"{n(coef)}{v}"
    if constant == 0:
        return c
    return f"{c} {MINUS if constant < 0 else '+'} {abs(constant)}"


def quad_text(b: int, c: int) -> str:
    """``x^2 + 5x + 6`` style answer text (ASCII)."""
    s = "x^2"
    if b != 0:
        s += f" {'-' if b < 0 else '+'} {'' if abs(b) == 1 else abs(b)}x"
    if c != 0:
        s += f" {'-' if c < 0 else '+'} {abs(c)}"
    return s


def quad_prompt(b: int, c: int) -> str:
    return quad_text(b, c).replace("x^2", "x²", 1).replace(" - ", f" {MINUS} ")


def factor_text(r: int) -> str:
    return "x" if r == 0 else f"(x {'+' if r < 0 else '-'} {abs(r)})"


def _sign(v: int) -> int:
    return (v > 0) - (v < 0)


@topic("evaluate-expressions", "Evaluating expressions", "algebra", (6, 7),
       "Substitute values into algebraic expressions.")
def _evaluate_expressions(rng: Random, d: int) -> QuestionBody:
    x = rng.non_zero(-6, 6) if d == 3 else rng.int(1, 10)
    coef = rng.int(2, 9)
    k = rng.int(1, 20)
    if d == 3:
        p = rng.int(1, 3)
        ans = p * x * x - coef * x + k
        lead = "" if p == 1 else str(p)
        lead_times = "" if p == 1 else f"{p} {TIMES} "
        return numeric(f"Find the value of {lead}x² {MINUS} {coef}x + {k} when x = {n(x)}.", ans, [
            step("Substitute and follow the order of operations.",
                 f"{lead_times}({n(x)})² {MINUS} {coef} {TIMES} ({n(x)}) + {k}"),
            step("Evaluate.", f"{n(p * x * x)} {MINUS} {n(coef * x)} + {k} = {n(ans)}"),
        ])
    kk = -k if d == 2 else k
    ans = coef * x + kk
    sym = MINUS if d == 2 else "+"
    return numeric(f"Find the value of {lin(coef, kk)} when x = {x}.", ans, [
        step("Replace x with its value.", f"{coef} {TIMES} {x} {sym} {k}"),
        step("Multiply first, then add or subtract.", f"{coef * x} {sym} {k} = {ans}"),
    ])


@topic("one-step-equations", "One-step equations", "algebra", (6, 7),
       "Solve x + a = b, ax = b and x ÷ a = b.")
def _one_step_equations(rng: Random, d: int) -> QuestionBody:
    x = rng.non_zero(-15, 15) if d == 3 else rng.int(1, 20)
    k = rng.int(2, 12)
    kind = rng.int(0, 1) if d == 1 else rng.int(0, 2)
    if kind == 0:
        b = x + k
        return numeric(f"Solve: x + {k} = {n(b)}", x,
                       [step(f"Subtract {k} from both sides.", f"x = {n(b)} {MINUS} {k} = {n(x)}")], variable="x")
    if kind == 1:
        return numeric(f"Solve: {k}x = {n(k * x)}", x,
                       [step(f"Divide both sides by {k}.", f"x = {n(k * x)} {DIV} {k} = {n(x)}")], variable="x")
    return numeric(f"Solve: x {DIV} {k} = {n(x)}", x * k,
                   [step(f"Multiply both sides by {k}.", f"x = {n(x)} {TIMES} {k} = {n(x * k)}")], variable="x")


@topic("two-step-equations", "Two-step equations", "algebra", (7, 8),
       "Solve equations such as 3x + 5 = 20.")
def _two_step_equations(rng: Random, d: int) -> QuestionBody:
    x = rng.int(1, 12) if d == 1 else rng.non_zero(-12, 12)
    a = rng.pick([-9, -8, -7, -6, -5, -4, -3, -2, 2, 3, 4, 5, 6, 7, 8, 9]) if d == 3 else rng.int(2, 9)
    b = rng.non_zero(-20, 20)
    c = a * x + b
    return numeric(f"Solve: {lin(a, b)} = {n(c)}", x, [
        step(f"{'Subtract' if b > 0 else 'Add'} {abs(b)} {'from' if b > 0 else 'to'} both sides.",
             f"{lin(a, 0)} = {n(c - b)}"),
        step(f"Divide both sides by {n(a)}.", f"x = {n(c - b)} {DIV} {n(a)} = {n(x)}"),
        step("Check.", f"{n(a)} {TIMES} {pn(x)} {MINUS if b < 0 else '+'} {abs(b)} = {n(c)}"),
    ], variable="x")


@topic("multi-step-equations", "Multi-step equations", "algebra", (8, 9),
       "Solve equations with brackets and variables on both sides.")
def _multi_step_equations(rng: Random, d: int) -> QuestionBody:
    x = rng.non_zero(-10, 10)
    if d == 1:
        a = rng.int(2, 6)
        b = rng.non_zero(-9, 9)
        c = a * (x + b)
        return numeric(f"Solve: {a}(x {MINUS if b < 0 else '+'} {abs(b)}) = {n(c)}", x, [
            step(f"Divide both sides by {a}.", f"x {MINUS if b < 0 else '+'} {abs(b)} = {n(c // a)}"),
            step(f"{'Subtract' if b > 0 else 'Add'} {abs(b)}.", f"x = {n(x)}"),
        ], variable="x")
    a = rng.int(2, 9)
    c = rng.int(1, 8)
    while c == a:
        c = rng.int(1, 8)
    if d == 3 and rng.chance(0.5):
        a, c = -a, c
    b = rng.non_zero(-15, 15)
    dd = (a - c) * x + b
    return numeric(f"Solve: {lin(a, b)} = {lin(c, dd)}", x, [
        step(f"Subtract {c}x from both sides.", f"{lin(a - c, b)} = {n(dd)}"),
        step(f"{'Subtract' if b > 0 else 'Add'} {abs(b)} on both sides.", f"{lin(a - c, 0)} = {n(dd - b)}"),
        step(f"Divide by {n(a - c)}.", f"x = {n(x)}"),
    ], variable="x")


_FLIP = {"<": ">", ">": "<", "≤": "≥", "≥": "≤"}


@topic("inequalities", "Solving inequalities", "algebra", (7, 9),
       "Solve linear inequalities, flipping the sign when dividing by a negative.")
def _inequalities(rng: Random, d: int) -> QuestionBody:
    x = rng.int(-8, 12)
    a = -rng.int(2, 6) if d == 3 else 1 if d == 1 else rng.int(2, 6)
    b = rng.non_zero(-10, 10)
    op_sym = rng.pick(["<", ">", "≤", "≥"])
    c = a * x + b
    final_op = _FLIP[op_sym] if a < 0 else op_sym
    ascii_op = final_op.replace("≤", "<=").replace("≥", ">=")
    sol = [step(f"{'Subtract' if b > 0 else 'Add'} {abs(b)} on both sides.", f"{lin(a, 0)} {op_sym} {n(c - b)}")]
    if a != 1:
        sol.append(step(
            f"Divide by {n(a)}. Dividing by a negative number reverses the inequality sign."
            if a < 0 else f"Divide by {a}.",
            f"x {final_op} {n(x)}",
        ))
    return QuestionBody(
        prompt=f"Solve: {lin(a, b)} {op_sym} {n(c)}",
        answer=f"x {ascii_op} {x}",
        kind="inequality",
        variable="x",
        solution=sol,
        hint="Type the answer like x < 4 or x >= -2.",
    )


@topic("linear-functions", "Linear functions", "functions-and-sequences", (8, 9),
       "Evaluate f(x) = mx + b and find the input that gives an output.")
def _linear_functions(rng: Random, d: int) -> QuestionBody:
    m = rng.non_zero(-6, 6)
    b = rng.int(-10, 10)
    x = rng.int(-5, 8)
    y = m * x + b
    if d == 1:
        return numeric(f"f(x) = {lin(m, b)}. Find f({n(x)}).", y, [
            step("Substitute the input.",
                 f"f({n(x)}) = {n(m)} {TIMES} {pn(x)} {MINUS if b < 0 else '+'} {abs(b)} = {n(y)}"),
        ])
    if d == 2:
        return numeric(f"f(x) = {lin(m, b)}. For which x is f(x) = {n(y)}?", x, [
            step("Set the function equal to the output and solve.", f"{lin(m, b)} = {n(y)}"),
            step("Solve for x.", f"x = {n(x)}"),
        ], variable="x")
    x2 = x + rng.int(1, 5)
    y2 = m * x2 + b
    return numeric(
        f"A line passes through ({n(x)}, {n(y)}) and ({n(x2)}, {n(y2)}). What is its y-intercept?", b, [
            step("Find the slope.", f"m = ({n(y2)} {MINUS} {pn(y)}) / ({n(x2)} {MINUS} {pn(x)}) = {n(m)}"),
            step("Substitute a point into y = mx + b.", f"{n(y)} = {n(m)} {TIMES} {pn(x)} + b, so b = {n(b)}"),
        ])


@topic("slope", "Slope of a line", "functions-and-sequences", (8, 9),
       "Find the slope between two points as a fraction in simplest form.")
def _slope(rng: Random, d: int) -> QuestionBody:
    x1 = rng.int(-6, 6)
    y1 = rng.int(-6, 6)
    dx = 1 if d == 1 else rng.non_zero(-6, 6)
    dy = rng.int(-8, 8)
    if d == 1:
        dx = 1 if rng.int(1, 4) == 1 else rng.pick([1, 2])
    x2 = x1 + dx
    y2 = y1 + dy
    m = rat(dy, dx)
    return QuestionBody(
        prompt=f"What is the slope of the line through ({n(x1)}, {n(y1)}) and ({n(x2)}, {n(y2)})?",
        answer=format_fraction(m),
        kind="fraction",
        form="simplest",
        solution=[
            step("Slope = change in y ÷ change in x.",
                 f"({n(y2)} {MINUS} {pn(y1)}) / ({n(x2)} {MINUS} {pn(x1)}) = {n(dy)}/{n(dx)}"),
            step("Simplify.", format_fraction(m)),
        ],
    )


@topic("systems-of-equations", "Systems of linear equations", "algebra", (8, 10),
       "Solve two linear equations in two unknowns by substitution or elimination.")
def _systems(rng: Random, d: int) -> QuestionBody:
    x = rng.int(-6, 8)
    y = rng.int(-6, 8)
    a1, b1, a2, b2 = 1, 1, 1, -1
    if d >= 2:
        while True:
            a1 = rng.non_zero(-5, 5)
            b1 = rng.non_zero(-5, 5)
            a2 = rng.non_zero(-5, 5)
            b2 = rng.non_zero(-5, 5)
            if not (a1 * b2 - a2 * b1 == 0 or (d == 2 and abs(b1) != 1)):
                break
    c1 = a1 * x + b1 * y
    c2 = a2 * x + b2 * y

    def eq(p: int, q: int, r: int) -> str:
        coef = "" if abs(q) == 1 else str(abs(q))
        return f"{lin(p, 0)} {MINUS if q < 0 else '+'} {coef}y = {n(r)}"

    return QuestionBody(
        prompt=f"Solve the system:  {eq(a1, b1, c1)}  and  {eq(a2, b2, c2)}",
        answer=f"x = {x}, y = {y}",
        kind="pair",
        solution=[
            step("Eliminate one variable by adding or subtracting multiples of the equations (or substitute)."),
            step("Solve for the remaining variable, then substitute back.", f"x = {n(x)}, y = {n(y)}"),
            step("Check in both equations.", f"{eq(a1, b1, c1)} ✓  {eq(a2, b2, c2)} ✓"),
        ],
        hint="Type the answer like x = 2, y = -1.",
    )


@topic("expand-binomials", "Expanding brackets", "algebra", (9, 10),
       "Multiply out a(x + b) and (x + p)(x + q).")
def _expand_binomials(rng: Random, d: int) -> QuestionBody:
    if d == 1:
        a = rng.int(2, 9)
        b = rng.non_zero(-9, 9)
        return QuestionBody(
            prompt=f"Expand: {a}(x {MINUS if b < 0 else '+'} {abs(b)})",
            answer=f"{a}x {'-' if b < 0 else '+'} {abs(a * b)}",
            kind="expression",
            solution=[step("Multiply each term inside the bracket by the number outside.",
                           f"{a} {TIMES} x + {a} {TIMES} {pn(b)} = {a}x {MINUS if b < 0 else '+'} {abs(a * b)}")],
        )
    p = rng.non_zero(-9, 9)
    q = -p if d == 3 else rng.non_zero(-9, 9)
    b = p + q
    c = p * q

    def fp(k: int) -> str:
        return f"(x {MINUS if k < 0 else '+'} {abs(k)})"

    return QuestionBody(
        prompt=f"Expand: {fp(p)}{fp(q)}",
        answer=quad_text(b, c),
        kind="expression",
        solution=[
            step("Multiply each term in the first bracket by each term in the second (FOIL).",
                 f"x² {MINUS if q < 0 else '+'} {abs(q)}x {MINUS if p < 0 else '+'} {abs(p)}x {MINUS if c < 0 else '+'} {abs(c)}"),
            step("Collect like terms.", quad_prompt(b, c)),
        ],
        hint="Use ^ for powers, e.g. x^2 + 5x + 6.",
    )


@topic("factor-quadratics", "Factoring quadratics", "algebra", (9, 10),
       "Factor x² + bx + c into two binomials.")
def _factor_quadratics(rng: Random, d: int) -> QuestionBody:
    r1 = rng.non_zero(-9, 9)
    r2 = rng.int(1, 9) * _sign(r1) if d == 1 else rng.non_zero(-9, 9)
    b = -(r1 + r2)
    c = r1 * r2
    return QuestionBody(
        prompt=f"Factor completely: {quad_prompt(b, c)}",
        answer=f"{factor_text(r1)}{factor_text(r2)}",
        kind="expression",
        form="factored",
        solution=[
            step(f"Find two numbers that multiply to {n(c)} and add to {n(b)}.",
                 f"{n(-r1)} {TIMES} {pn(-r2)} = {n(c)},  {n(-r1)} + {pn(-r2)} = {n(b)}"),
            step("Write the factors.", f"{factor_text(r1)}{factor_text(r2)}".replace("-", MINUS)),
        ],
        hint="Write it like (x + 2)(x - 3).",
    )


@topic("quadratic-equations", "Solving quadratic equations", "algebra", (9, 11),
       "Solve quadratics with integer roots by factoring, and count real solutions.")
def _quadratic_equations(rng: Random, d: int) -> QuestionBody:
    if d == 3:
        b = rng.int(-10, 10)
        c = rng.int(-15, 15)
        disc = b * b - 4 * c
        count = "2" if disc > 0 else "1" if disc == 0 else "0"
        if disc > 0:
            verdict = "Positive discriminant: two real solutions."
        elif disc == 0:
            verdict = "Zero discriminant: one repeated solution."
        else:
            verdict = "Negative discriminant: no real solutions."
        return choice(f"How many real solutions does {quad_prompt(b, c)} = 0 have?", count, ["0", "1", "2"], [
            step("Use the discriminant b² − 4ac.", f"{n(b)}² {MINUS} 4 {TIMES} 1 {TIMES} {n(c)} = {n(disc)}"),
            step(verdict),
        ])
    r1 = rng.int(-9, 9)
    r2 = rng.int(-9, 9)
    if d == 1:
        r2 = 0
    b = -(r1 + r2)
    c = r1 * r2
    roots = sorted({r1, r2})
    return QuestionBody(
        prompt=f"Solve: {quad_prompt(b, c)} = 0",
        answer=" or ".join(f"x = {r}" for r in roots),
        kind="set",
        solution=[
            step("Factor the left side.", f"{factor_text(r1)}{factor_text(r2)} = 0".replace("-", MINUS)),
            step("Set each factor equal to zero.", " or ".join(f"x = {n(r)}" for r in roots)),
        ],
        hint="List the solutions, e.g. x = -3 or x = 2.",
    )


@topic("sequences", "Arithmetic and geometric sequences", "functions-and-sequences", (8, 11),
       "Find the nth term of arithmetic and geometric sequences.")
def _sequences(rng: Random, d: int) -> QuestionBody:
    if d <= 2:
        a1 = rng.int(-10, 20)
        diff = rng.non_zero(-7, 9)
        k = rng.int(5, 8) if d == 1 else rng.int(15, 60)
        terms = [a1 + i * diff for i in range(4)]
        ans = a1 + (k - 1) * diff
        return numeric(f"What is term number {k} of the sequence {', '.join(n(t) for t in terms)}, …?", ans, [
            step(f"The common difference is {n(diff)}."),
            step("Use aₙ = a₁ + (n − 1)d.", f"{n(a1)} + ({k} {MINUS} 1) {TIMES} {pn(diff)} = {n(ans)}"),
        ])
    a1 = rng.int(1, 5)
    r = rng.pick([2, 3, -2])
    k = rng.int(5, 8)
    terms = [a1 * r**i for i in range(4)]
    ans = a1 * r ** (k - 1)
    return numeric(f"What is term number {k} of the geometric sequence {', '.join(n(t) for t in terms)}, …?", ans, [
        step(f"The common ratio is {n(r)}."),
        step("Use aₙ = a₁ × r^(n − 1).", f"{a1} {TIMES} ({n(r)})^{k - 1} = {n(ans)}"),
    ])
