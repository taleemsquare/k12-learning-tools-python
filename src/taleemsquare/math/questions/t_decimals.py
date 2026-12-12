"""Decimals, percentages, ratio and proportion topics."""

# ruff: noqa: E501
from __future__ import annotations

from typing import List

from ..._jsnum import js_round, js_str, to_fixed
from ..._rng import Random
from ..fmt import format_int, format_number, round_to
from ..rational import format_decimal, format_fraction, gcd, rat
from ._define import registrar
from .helpers import numeric, step
from .models import QuestionBody, Topic

TOPICS: List[Topic] = []
topic = registrar(TOPICS)

MINUS = "−"
TIMES = "×"
DIV = "÷"


def dec(units: int, places: int) -> float:
    """A decimal with ``places`` places from an integer number of hundredths etc."""
    return round_to(units / 10**places, places)


def show(x: float) -> str:
    return format_number(x, 6)


@topic("decimal-place-value", "Decimal place value", "decimals-and-percentages", (4, 5),
       "Name the digit in the tenths, hundredths or thousandths place.")
def _decimal_place_value(rng: Random, d: int) -> QuestionBody:
    places = 1 if d == 1 else 2 if d == 2 else 3
    names = ["tenths", "hundredths", "thousandths"]
    whole = rng.int(0, 99)
    digits = [rng.int(1, 9) for _ in range(places)]
    text = f"{whole}.{''.join(str(v) for v in digits)}"
    pos = rng.int(0, places - 1)
    return numeric(f"What digit is in the {names[pos]} place of {text}?", digits[pos], [
        step("Count places after the decimal point: tenths, hundredths, thousandths.",
             f"The {names[pos]} digit of {text} is {digits[pos]}."),
    ])


@topic("decimal-add-subtract", "Adding and subtracting decimals", "decimals-and-percentages", (5, 6),
       "Add and subtract decimals by lining up the decimal points.")
def _decimal_add_subtract(rng: Random, d: int) -> QuestionBody:
    places = 1 if d == 1 else 2
    x = dec(rng.int(10, 999), places)
    y = dec(rng.int(10, 999), 1 if d == 3 else places)
    subtract = d >= 2 and rng.chance(0.5)
    if subtract and y > x:
        x, y = y, x
    ans = round_to(x - y if subtract else x + y, 3)
    sym = MINUS if subtract else "+"
    return numeric(f"{show(x)} {sym} {show(y)} = ?", ans, [
        step("Line up the decimal points (add zeros to make the same number of places if it helps).",
             f"{to_fixed(x, 2)} {sym} {to_fixed(y, 2)}"),
        step("Subtract as with whole numbers." if subtract else "Add as with whole numbers.", show(ans)),
    ])


@topic("decimal-multiply-divide", "Multiplying and dividing decimals", "decimals-and-percentages", (5, 6),
       "Multiply and divide decimals by whole numbers, powers of ten and decimals.")
def _decimal_multiply_divide(rng: Random, d: int) -> QuestionBody:
    if d == 1:
        x = dec(rng.int(11, 999), 2)
        p = rng.pick([10, 100, 1000])
        ans = round_to(x * p, 4)
        places = len(str(p)) - 1
        return numeric(f"{show(x)} {TIMES} {format_int(p)} = ?", ans, [
            step(f"Multiplying by {p} moves each digit {places} place{'s' if p > 10 else ''} to the left (the decimal point moves right).",
                 show(ans)),
        ])
    if d == 2:
        x = dec(rng.int(11, 99), 1)
        y = rng.int(2, 9)
        ans = round_to(x * y, 4)
        tenths = int(js_round(x * 10))
        return numeric(f"{show(x)} {TIMES} {y} = ?", ans, [
            step(f"Multiply {tenths} {TIMES} {y} = {tenths * y}, then put back 1 decimal place.", show(ans)),
        ])
    divisor = dec(rng.int(2, 9), 1)
    q = rng.int(2, 40)
    dividend = round_to(divisor * q, 4)
    return numeric(f"{show(dividend)} {DIV} {show(divisor)} = ?", q, [
        step("Multiply both numbers by 10 so the divisor is a whole number.",
             f"{show(round_to(dividend * 10, 4))} {DIV} {int(js_round(divisor * 10))}"),
        step("Divide.", str(q)),
    ])


@topic("fraction-decimal-percent", "Fractions, decimals and percentages", "decimals-and-percentages", (6, 7),
       "Convert between fractions, decimals and percentages.")
def _fraction_decimal_percent(rng: Random, d: int) -> QuestionBody:
    dens = [2, 4, 5, 8, 10, 20, 25, 50]
    den = rng.pick(dens)
    num = rng.int(1, den - 1)
    value = rat(num, den)
    decimal = format_decimal(value)
    percent = round_to((num / den) * 100, 4)
    if d == 1:
        return numeric(f"Write {num}/{den} as a decimal.", float(decimal), [
            step(f"Divide {num} by {den}, or make the denominator a power of 10.", f"{num}/{den} = {decimal}"),
        ])
    if d == 2:
        return QuestionBody(
            prompt=f"Write {decimal} as a percentage.",
            answer=f"{format_number(percent, 4)}%",
            accept=[format_number(percent, 4)],
            kind="number",
            solution=[step("Multiply by 100 (move the decimal point two places right).",
                           f"{decimal} {TIMES} 100 = {format_number(percent, 4)}%")],
        )
    return QuestionBody(
        prompt=f"Write {format_number(percent, 4)}% as a fraction in simplest form.",
        answer=format_fraction(value),
        kind="fraction",
        form="simplest",
        solution=[
            step("Write the percent over 100.", f"{format_number(percent, 4)}/100"),
            step("Simplify.", format_fraction(value)),
        ],
    )


@topic("percent-of-number", "Percentage of a number", "decimals-and-percentages", (6, 7),
       "Find a percentage of an amount, including discounts.")
def _percent_of_number(rng: Random, d: int) -> QuestionBody:
    if d == 1:
        pct = rng.pick([10, 20, 25, 50, 75])
    elif d == 2:
        pct = rng.pick([5, 15, 30, 35, 40, 60, 80])
    else:
        pct = rng.pick([12, 15, 18, 35, 45, 65])
    base = rng.int(4, 40) * 10 if d == 3 else rng.int(2, 20) * 20
    part = round_to((pct / 100) * base, 4)
    if d == 3:
        sale = round_to(base - part, 4)
        return numeric(
            f"A jacket costs ${base}. It is {pct}% off. What is the sale price in dollars?", sale, [
                step("Find the discount.", f"{pct}% of {base} = {show(part)}"),
                step("Subtract it from the price.", f"{base} {MINUS} {show(part)} = {show(sale)}"),
            ],
            accept=[f"${show(sale)}"],
        )
    return numeric(f"What is {pct}% of {base}?", part, [
        step("Change the percent to a decimal and multiply.", f"{js_str(pct / 100)} {TIMES} {base} = {show(part)}"),
    ])


@topic("percent-change", "Percentage increase and decrease", "decimals-and-percentages", (7, 8),
       "Find the percentage change between two values.")
def _percent_change(rng: Random, d: int) -> QuestionBody:
    frm = rng.pick([20, 25, 40, 50, 80, 120, 200, 250])
    pct = rng.pick([10, 20, 25, 50] if d == 1 else [5, 15, 30, 35, 40, 60, 75])
    up = d == 1 or rng.chance(0.5)
    to = round_to(frm * (1 + (pct if up else -pct) / 100), 4)
    return QuestionBody(
        prompt=f"A value changes from {frm} to {show(to)}. What is the percentage {'increase' if up else 'decrease'}?",
        answer=f"{pct}%",
        accept=[str(pct)],
        kind="number",
        solution=[
            step("Find the change.", f"{show(to)} {MINUS} {frm} = {show(round_to(to - frm, 4))}"),
            step("Divide by the original value and multiply by 100.",
                 f"{show(abs(round_to(to - frm, 4)))} {DIV} {frm} {TIMES} 100 = {pct}%"),
        ],
    )


@topic("ratios", "Simplifying ratios", "ratio-and-proportion", (6, 7),
       "Write ratios in simplest form and share amounts in a ratio.")
def _ratios(rng: Random, d: int) -> QuestionBody:
    p = rng.int(1, 9)
    q = rng.int(1, 9)
    while gcd(p, q) != 1 or p == q:
        p = rng.int(1, 9)
        q = rng.int(1, 9)
    if d == 3:
        total = (p + q) * rng.int(2, 12)
        share = (total // (p + q)) * p
        return numeric(f"Share {total} in the ratio {p}:{q}. How much is the first share?", share, [
            step(f"There are {p} + {q} = {p + q} parts."),
            step("Find one part, then multiply.", f"{total} {DIV} {p + q} = {total // (p + q)},  {TIMES} {p} = {share}"),
        ])
    k = rng.int(2, 6 if d == 1 else 15)
    return QuestionBody(
        prompt=f"Write the ratio {p * k}:{q * k} in simplest form.",
        answer=f"{p}:{q}",
        accept=[f"{p} : {q}", f"{p} to {q}"],
        kind="text",
        solution=[step(f"Divide both parts by their greatest common factor, {k}.",
                       f"{p * k} {DIV} {k} = {p},  {q * k} {DIV} {k} = {q}")],
    )


_SCENARIOS = [
    ("A car travels {a} km in {b} hours.", "How many km does it travel per hour?"),
    ("{b} notebooks cost {a} dollars.", "What is the cost of one notebook in dollars?"),
    ("A printer prints {a} pages in {b} minutes.", "How many pages does it print per minute?"),
    ("A cyclist rides {a} miles in {b} hours.", "What is the speed in miles per hour?"),
]


@topic("unit-rate", "Unit rates", "ratio-and-proportion", (6, 7),
       "Find the rate for one unit (speed, price per item).")
def _unit_rate(rng: Random, d: int) -> QuestionBody:
    what, ask = rng.pick(_SCENARIOS)
    units = rng.int(2, 5 if d == 1 else 12)
    rate = round_to(rng.int(15, 95) / 2, 1) if d == 3 else rng.int(3, 60)
    amount = round_to(rate * units, 2)
    text = what.replace("{a}", show(amount), 1).replace("{b}", str(units), 1)
    return numeric(f"{text} {ask}", rate, [
        step("Divide the amount by the number of units.", f"{show(amount)} {DIV} {units} = {show(rate)}"),
    ])


@topic("proportions", "Solving proportions", "ratio-and-proportion", (7, 8),
       "Solve a/b = c/x with cross-multiplication and scale-factor reasoning.")
def _proportions(rng: Random, d: int) -> QuestionBody:
    p = rng.int(1, 9)
    q = rng.int(p + 1, 12)
    k = rng.int(2, 5 if d == 1 else 12)
    if d == 3:
        return numeric(
            f"A recipe uses {p} cups of flour for {q} muffins. How many cups are needed for {q * k} muffins?",
            p * k, [
                step("Set up a proportion.", f"{p}/{q} = x/{q * k}"),
                step("Cross-multiply and solve.", f"x = {p} {TIMES} {q * k} {DIV} {q} = {p * k}"),
            ])
    missing_top = rng.chance(0.5)
    if missing_top:
        return numeric(f"Solve for x:  {p}/{q} = x/{q * k}", p * k, [
            step(f"The denominator is multiplied by {k}."),
            step("So multiply the numerator by the same factor.", f"x = {p} {TIMES} {k} = {p * k}"),
        ])
    return numeric(f"Solve for x:  {p}/{q} = {p * k}/x", q * k, [
        step("Cross-multiply.", f"{p}x = {q} {TIMES} {p * k}"),
        step("Divide.", f"x = {q * p * k} {DIV} {p} = {q * k}"),
    ])


@topic("simple-interest", "Simple interest", "ratio-and-proportion", (7, 8),
       "Use I = P × r × t to find simple interest.")
def _simple_interest(rng: Random, d: int) -> QuestionBody:
    principal = rng.int(2, 50) * 100
    rate = rng.pick([2, 4, 5, 10] if d == 1 else [1.5, 2.5, 3, 3.5, 4.5, 6])
    years = rng.int(1, 10 if d == 3 else 5)
    interest = round_to((principal * rate * years) / 100, 2)
    if d == 3:
        total = round_to(principal + interest, 2)
        return numeric(
            f"${principal} is invested at {js_str(rate)}% simple interest per year for {years} years. What is the total amount at the end, in dollars?",
            total, [
                step("Interest = P × r × t.",
                     f"{principal} {TIMES} {js_str(rate / 100)} {TIMES} {years} = {show(interest)}"),
                step("Add it to the principal.", f"{principal} + {show(interest)} = {show(total)}"),
            ])
    return numeric(
        f"Find the simple interest on ${principal} at {js_str(rate)}% per year for {years} year{'s' if years > 1 else ''}, in dollars.",
        interest, [
            step("Interest = P × r × t (r as a decimal).",
                 f"{principal} {TIMES} {js_str(rate / 100)} {TIMES} {years} = {show(interest)}"),
        ])


