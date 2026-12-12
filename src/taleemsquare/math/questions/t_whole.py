"""Whole-number topics: counting, place value, the four operations, number theory, powers."""

# ruff: noqa: E501
from __future__ import annotations

import math
from typing import List

from ..._jsnum import js_str
from ..._rng import Random
from ..fmt import format_int
from ..rational import gcd, lcm
from ._define import registrar
from .helpers import choice, compare_symbol, n, numeric, step
from .models import QuestionBody, Topic

TOPICS: List[Topic] = []
topic = registrar(TOPICS)

PLACE_NAMES = ["ones", "tens", "hundreds", "thousands", "ten thousands", "hundred thousands"]
MINUS = "−"
TIMES = "×"
DIV = "÷"


@topic("count-on", "Counting on and back", "counting-and-place-value", (0, 1),
       "Say the number that comes just after or just before, and count on in ones.")
def _count_on(rng: Random, d: int) -> QuestionBody:
    if d == 1:
        x = rng.int(1, 19)
        return numeric(f"What number comes just after {x}?", x + 1,
                       [step(f"Count on one from {x}.", f"{x}, {x + 1}")])
    if d == 2:
        x = rng.int(2, 30)
        return numeric(f"What number comes just before {x}?", x - 1,
                       [step(f"Count back one from {x}.", f"{x}, {x - 1}")])
    x = rng.int(10, 90)
    k = rng.int(2, 5)
    seq = [x + i + 1 for i in range(k)]
    return numeric(f"Start at {x} and count on {k}. Where do you stop?", x + k,
                   [step(f"Count on {k} from {x}.", ", ".join(str(v) for v in seq))])


@topic("compare-numbers", "Comparing numbers", "counting-and-place-value", (0, 2),
       "Compare two whole numbers using <, > or =.")
def _compare_numbers(rng: Random, d: int) -> QuestionBody:
    mx = 10 if d == 1 else 100 if d == 2 else 1000
    x = rng.int(0, mx)
    y = x if rng.chance(0.15) else rng.int(0, mx)
    if d >= 2 and x >= 10 and rng.chance(0.4):
        # Same digits swapped (e.g. 47 and 74) to test place value.
        swapped = int(str(x)[::-1])
        if swapped <= mx:
            y = swapped
    sym = compare_symbol(x, y)
    return choice(
        f"Which sign makes this true?  {x} __ {y}",
        sym,
        ["<", ">", "="],
        [step(
            "Both numbers are the same."
            if x == y
            else f"Compare the digits from the left. {max(x, y)} is greater than {min(x, y)}.",
            f"{x} {sym} {y}",
        )],
        hint="The open side of < or > faces the bigger number.",
    )


@topic("add-within-10", "Adding within 10", "addition-and-subtraction", (0, 1),
       "Add two numbers with a total of 10 or less, including missing addends.")
def _add_within_10(rng: Random, d: int) -> QuestionBody:
    if d == 3:
        total = rng.int(4, 10)
        x = rng.int(0, total)
        return numeric(f"{x} + __ = {total}", total - x,
                       [step(f"Count on from {x} to {total}.", f"{total} {MINUS} {x} = {total - x}")])
    total = rng.int(2 if d == 1 else 6, 5 if d == 1 else 10)
    x = rng.int(0, total)
    return numeric(f"{x} + {total - x} = ?", total,
                   [step(f"Start at {x} and count on {total - x}.", f"{x} + {total - x} = {total}")])


@topic("add-within-20", "Adding within 20", "addition-and-subtraction", (1, 2),
       "Addition facts to 20, using make-ten and missing addends.")
def _add_within_20(rng: Random, d: int) -> QuestionBody:
    if d == 1:
        x = rng.int(10, 15)
        y = rng.int(1, 19 - x)
        return numeric(f"{x} + {y} = ?", x + y,
                       [step("Add the ones; the ten stays the same.", f"{x} + {y} = {x + y}")])
    if d == 2:
        x = rng.int(5, 9)
        y = rng.int(11 - x, 9)
        to_ten = 10 - x
        return numeric(f"{x} + {y} = ?", x + y, [
            step(f"Make a ten: split {y} into {to_ten} and {y - to_ten}.", f"{x} + {to_ten} = 10"),
            step("Add what is left.", f"10 + {y - to_ten} = {x + y}"),
        ])
    total = rng.int(11, 18)
    x = rng.int(total - 9, 9)
    return numeric(f"__ + {x} = {total}", total - x, [
        step("Think: what plus the known number makes the total?", f"{total} {MINUS} {x} = {total - x}"),
    ])


@topic("subtract-within-20", "Subtracting within 20", "addition-and-subtraction", (1, 2),
       "Subtraction facts to 20, counting back and using known facts.")
def _subtract_within_20(rng: Random, d: int) -> QuestionBody:
    if d == 1:
        x = rng.int(3, 10)
        y = rng.int(0, x)
        return numeric(f"{x} {MINUS} {y} = ?", x - y,
                       [step(f"Count back {y} from {x}.", f"{x} {MINUS} {y} = {x - y}")])
    if d == 2:
        x = rng.int(11, 18)
        y = rng.int(x - 9, 9)
        return numeric(f"{x} {MINUS} {y} = ?", x - y, [
            step(f"Subtract back to 10 first: {x} {MINUS} {x - 10} = 10."),
            step(f"Then take away the rest: 10 {MINUS} {y - (x - 10)} = {x - y}.",
                 f"{x} {MINUS} {y} = {x - y}"),
        ])
    x = rng.int(11, 20)
    ans = rng.int(2, 9)
    return numeric(f"{x} {MINUS} __ = {x - ans}", ans, [
        step("Find the difference between the two numbers.", f"{x} {MINUS} {x - ans} = {ans}"),
    ])


@topic("add-two-digit", "Adding two-digit numbers", "addition-and-subtraction", (2, 3),
       "Add two-digit numbers with and without regrouping.")
def _add_two_digit(rng: Random, d: int) -> QuestionBody:
    if d == 1:
        t1 = rng.int(1, 7)
        t2 = rng.int(1, 8 - t1)
        o1 = rng.int(0, 8)
        o2 = rng.int(0, 9 - o1)
        x = t1 * 10 + o1
        y = t2 * 10 + o2
    elif d == 2:
        o1 = rng.int(2, 9)
        o2 = rng.int(10 - o1, 9)
        t1 = rng.int(1, 6)
        t2 = rng.int(1, 8 - t1)
        x = t1 * 10 + o1
        y = t2 * 10 + o2
    else:
        x = rng.int(45, 99)
        y = rng.int(101 - x, 99)
    ones = (x % 10) + (y % 10)
    regroup_note = " (regroup 10 ones as 1 ten)" if ones >= 10 else ""
    plus_ten = " + 10" if ones >= 10 else ""
    return numeric(f"{x} + {y} = ?", x + y, [
        step("Add the ones.", f"{x % 10} + {y % 10} = {ones}{regroup_note}"),
        step("Add the tens.",
             f"{(x // 10) * 10} + {(y // 10) * 10}{plus_ten} = {x + y - (ones % 10)}"),
        step("Put them together.", f"{x} + {y} = {x + y}"),
    ])


@topic("subtract-two-digit", "Subtracting two-digit numbers", "addition-and-subtraction", (2, 3),
       "Subtract two-digit numbers with and without regrouping.")
def _subtract_two_digit(rng: Random, d: int) -> QuestionBody:
    if d == 1:
        t1 = rng.int(3, 9)
        t2 = rng.int(1, t1 - 1)
        o1 = rng.int(3, 9)
        o2 = rng.int(0, o1)
        x = t1 * 10 + o1
        y = t2 * 10 + o2
    elif d == 2:
        t1 = rng.int(3, 9)
        t2 = rng.int(1, t1 - 1)
        o1 = rng.int(0, 7)
        o2 = rng.int(o1 + 1, 9)
        x = t1 * 10 + o1
        y = t2 * 10 + o2
    else:
        x = rng.pick([100, 100, 90, 80, 70])
        y = rng.int(11, x - 11)
    regroup = x % 10 < y % 10
    first = (
        step(f"You cannot take {y % 10} ones from {x % 10} ones, so regroup 1 ten as 10 ones.",
             f"{x} = {x // 10 - 1} tens and {(x % 10) + 10} ones")
        if regroup
        else step("Subtract the ones, then the tens.")
    )
    return numeric(f"{x} {MINUS} {y} = ?", x - y, [
        first,
        step("Subtract.", f"{x} {MINUS} {y} = {x - y}"),
        step("Check by adding back.", f"{x - y} + {y} = {x}"),
    ])


@topic("add-subtract-three-digit", "Adding and subtracting within 1,000", "addition-and-subtraction", (3, 4),
       "Column addition and subtraction of three-digit numbers, including regrouping across zero.")
def _add_subtract_three_digit(rng: Random, d: int) -> QuestionBody:
    if d == 1:
        x = rng.int(100, 599)
        y = rng.int(100, 999 - x)
        return numeric(f"{x} + {y} = ?", x + y, [
            step("Line up the digits by place value and add ones, tens, then hundreds, regrouping when a column makes 10 or more.",
                 f"{x} + {y} = {x + y}"),
        ])
    if d == 2:
        x = rng.int(300, 999)
        y = rng.int(101, x - 50)
        return numeric(f"{x} {MINUS} {y} = ?", x - y, [
            step("Line up the digits and subtract ones, tens, then hundreds, regrouping when needed.",
                 f"{x} {MINUS} {y} = {x - y}"),
            step("Check by adding.", f"{x - y} + {y} = {x}"),
        ])
    x = rng.int(2, 9) * 100 + rng.int(0, 9)
    y = rng.int(101, x - 1)
    first = (
        step(f"The tens digit of {x} is 0, so regroup from the hundreds first (1 hundred = 10 tens), then from the tens if needed.")
        if y % 100 > x % 100
        else step("Line up the digits by place value and subtract each column.")
    )
    return numeric(f"{x} {MINUS} {y} = ?", x - y, [
        first,
        step("Subtract column by column.", f"{x} {MINUS} {y} = {x - y}"),
        step("Check by adding.", f"{x - y} + {y} = {x}"),
    ])


@topic("place-value", "Place value", "counting-and-place-value", (1, 4),
       "Name the value of a digit in numbers up to the hundred thousands.")
def _place_value(rng: Random, d: int) -> QuestionBody:
    if d == 1:
        x = rng.int(11, 99)
        ask_tens = rng.chance(0.5)
        return numeric(
            f"How many {'tens' if ask_tens else 'ones'} are in the number {x}? (Count only the digit in that place.)",
            x // 10 if ask_tens else x % 10,
            [step(f"{x} = {x // 10} tens and {x % 10} ones.")],
        )
    digits = rng.int(3, 4) if d == 2 else rng.int(5, 6)
    x = rng.int(10 ** (digits - 1), 10**digits - 1)
    place = rng.int(1, digits - 1)
    digit = (x // 10**place) % 10
    if digit == 0:
        digit = rng.int(1, 9)
        x += digit * 10**place
    value = digit * 10**place
    # Python edition: when the digit appears more than once the question is ambiguous,
    # so name the place (the TypeScript edition omits this and is ambiguous for those numbers).
    where = f" in the {PLACE_NAMES[place]} place of" if str(x).count(str(digit)) > 1 else " in"
    return numeric(
        f"What is the value of the digit {digit}{where} {format_int(x)}?",
        value,
        [
            step(f"The {digit} is in the {PLACE_NAMES[place]} place."),
            step(f"Its value is {digit} {TIMES} {format_int(10**place)}.", format_int(value)),
        ],
        hint="Find which place the digit is in: ones, tens, hundreds…",
    )


@topic("rounding", "Rounding whole numbers", "counting-and-place-value", (3, 4),
       "Round to the nearest 10, 100 or 1,000.")
def _rounding(rng: Random, d: int) -> QuestionBody:
    to = 10 if d == 1 else 100 if d == 2 else 1000
    x = rng.int(to + 1, to * 100 - 1)
    r = math.floor(x / to + 0.5) * to
    rest = x % to
    half = to // 2
    return numeric(f"Round {format_int(x)} to the nearest {format_int(to)}.", r, [
        step(f"Look at the digit after the {format_int(to)}s place: the remainder is {rest}."),
        step(
            f"{rest} is {half} or more, so round up."
            if rest >= to / 2
            else f"{rest} is less than {half}, so round down.",
            format_int(r),
        ),
    ])


@topic("number-patterns", "Number patterns", "functions-and-sequences", (1, 4),
       "Find the next number in counting, skip-counting and growing patterns.")
def _number_patterns(rng: Random, d: int) -> QuestionBody:
    if d == 3:
        start = rng.int(1, 4)
        ratio = rng.pick([2, 3])
        seq = [start, start * ratio, start * ratio**2, start * ratio**3]
        return numeric(f"What comes next?  {', '.join(str(v) for v in seq)}, __", start * ratio**4, [
            step(f"Each number is {ratio} times the one before.", f"{seq[3]} {TIMES} {ratio} = {start * ratio**4}"),
        ])
    step_size = rng.pick([2, 5, 10]) if d == 1 else rng.pick([3, 4, 6, 7, 9, 11, 25])
    down = d == 2 and rng.chance(0.5)
    start = rng.int(step_size * 5, step_size * 5 + 60) if down else rng.int(0, 40)
    seq = [start - i * step_size if down else start + i * step_size for i in range(4)]
    nxt = start - 4 * step_size if down else start + 4 * step_size
    return numeric(f"What comes next?  {', '.join(str(v) for v in seq)}, __", nxt, [
        step(f"The pattern {'subtracts' if down else 'adds'} {step_size} each time.",
             f"{seq[3]} {MINUS if down else '+'} {step_size} = {nxt}"),
    ])


@topic("multiplication-facts", "Multiplication facts", "multiplication-and-division", (3, 4),
       "Times tables to 12 × 12, including missing factors.")
def _multiplication_facts(rng: Random, d: int) -> QuestionBody:
    mx = 5 if d == 1 else 10 if d == 2 else 12
    x = rng.int(0 if d == 1 else 2, mx)
    y = rng.int(1 if d == 1 else 2, 10 if d == 1 else mx)
    if d == 3 and rng.chance(0.5):
        return numeric(f"__ {TIMES} {y} = {x * y}", x, [
            step(f"Think of the {y} times table, or divide.", f"{x * y} {DIV} {y} = {x}"),
        ])
    return numeric(f"{x} {TIMES} {y} = ?", x * y, [step(f"{x} groups of {y}.", f"{x} {TIMES} {y} = {x * y}")])


@topic("division-facts", "Division facts", "multiplication-and-division", (3, 4),
       "Division facts related to the times tables to 12.")
def _division_facts(rng: Random, d: int) -> QuestionBody:
    mx = 5 if d == 1 else 10 if d == 2 else 12
    divisor = rng.int(2, mx)
    quotient = rng.int(1 if d == 1 else 2, mx)
    dividend = divisor * quotient
    return numeric(f"{dividend} {DIV} {divisor} = ?", quotient, [
        step(f"Ask: {divisor} times what makes {dividend}?",
             f"{divisor} {TIMES} {quotient} = {dividend}, so {dividend} {DIV} {divisor} = {quotient}"),
    ])


@topic("multiply-multi-digit", "Multi-digit multiplication", "multiplication-and-division", (4, 5),
       "Multiply up to three-digit by two-digit numbers using place value.")
def _multiply_multi_digit(rng: Random, d: int) -> QuestionBody:
    x = rng.int(12, 99) if d == 1 else rng.int(102, 999)
    y = rng.int(12, 99) if d == 3 else rng.int(2, 9)
    if y < 10:
        text = str(x)
        parts = [int(c) * 10 ** (len(text) - 1 - i) for i, c in enumerate(text)]
        parts = [p for p in parts if p > 0]
        return numeric(f"{format_int(x)} {TIMES} {y} = ?", x * y, [
            step("Split the bigger number by place value and multiply each part.",
                 ",  ".join(f"{p} {TIMES} {y} = {p * y}" for p in parts)),
            step("Add the parts.", f"{' + '.join(str(p * y) for p in parts)} = {format_int(x * y)}"),
        ])
    tens = (y // 10) * 10
    ones = y % 10
    return numeric(f"{format_int(x)} {TIMES} {y} = ?", x * y, [
        step(f"Split {y} into {tens} and {ones}."),
        step("Multiply by each part.",
             f"{x} {TIMES} {tens} = {format_int(x * tens)},  {x} {TIMES} {ones} = {format_int(x * ones)}"),
        step("Add.", f"{format_int(x * tens)} + {format_int(x * ones)} = {format_int(x * y)}"),
    ])


@topic("long-division", "Long division", "multiplication-and-division", (4, 6),
       "Divide up to four-digit numbers, with remainders written as R.")
def _long_division(rng: Random, d: int) -> QuestionBody:
    if d == 1:
        divisor = rng.int(2, 9)
        q = rng.int(11, math.floor(99 / divisor) if 99 / divisor > 11 else 12)
        return numeric(f"{divisor * q} {DIV} {divisor} = ?", q, [
            step("Divide the tens, then the ones.", f"{divisor} {TIMES} {q} = {divisor * q}"),
        ])
    if d == 2:
        divisor = rng.int(3, 9)
        q = rng.int(21, 199)
        r = rng.int(1, divisor - 1)
        dividend = divisor * q + r
        return QuestionBody(
            prompt=f"{dividend} {DIV} {divisor} = ?  (Write the remainder as R, e.g. 12 R 3.)",
            answer=f"{q} R {r}",
            kind="text",
            accept=[f"{q}r{r}", f"{q} remainder {r}", f"{q} rem {r}", f"{q} r. {r}"],
            solution=[
                step(f"How many times does {divisor} go into {dividend}?", f"{divisor} {TIMES} {q} = {divisor * q}"),
                step("The amount left over is the remainder.", f"{dividend} {MINUS} {divisor * q} = {r}"),
                step("Answer.", f"{q} R {r}"),
            ],
        )
    divisor = rng.int(12, 48)
    q = rng.int(21, 199)
    return numeric(f"{format_int(divisor * q)} {DIV} {divisor} = ?", q, [
        step("Estimate how many times the divisor fits into the first digits, multiply, subtract, then bring down the next digit."),
        step("Check by multiplying.", f"{divisor} {TIMES} {q} = {format_int(divisor * q)}"),
    ])


@topic("order-of-operations", "Order of operations", "algebra", (5, 7),
       "Brackets, exponents, multiplication and division, then addition and subtraction.")
def _order_of_operations(rng: Random, d: int) -> QuestionBody:
    if d == 1:
        x = rng.int(2, 20)
        y = rng.int(2, 9)
        z = rng.int(2, 9)
        return numeric(f"{x} + {y} {TIMES} {z} = ?", x + y * z, [
            step("Multiply before adding.", f"{y} {TIMES} {z} = {y * z}"),
            step("Then add.", f"{x} + {y * z} = {x + y * z}"),
        ])
    if d == 2:
        x = rng.int(2, 12)
        y = rng.int(2, 12)
        z = rng.int(2, 6)
        w = rng.int(1, (x + y) * z - 1)
        ans = (x + y) * z - w
        return numeric(f"({x} + {y}) {TIMES} {z} {MINUS} {w} = ?", ans, [
            step("Brackets first.", f"{x} + {y} = {x + y}"),
            step("Then multiply.", f"{x + y} {TIMES} {z} = {(x + y) * z}"),
            step("Then subtract.", f"{(x + y) * z} {MINUS} {w} = {ans}"),
        ])
    p = rng.int(2, 6)
    q = rng.int(1, p - 1)
    k = rng.int(2, 5)
    x = rng.int(1, 30)
    ans = x + k * (p - q) ** 2
    return numeric(f"{x} + {k} {TIMES} ({p} {MINUS} {q})² = ?", ans, [
        step("Brackets first.", f"{p} {MINUS} {q} = {p - q}"),
        step("Then the exponent.", f"{p - q}² = {(p - q) ** 2}"),
        step("Then multiply.", f"{k} {TIMES} {(p - q) ** 2} = {k * (p - q) ** 2}"),
        step("Then add.", f"{x} + {k * (p - q) ** 2} = {ans}"),
    ])


@topic("factors-multiples", "Factors and multiples", "number-theory", (4, 6),
       "Multiples, greatest common factor and least common multiple.")
def _factors_multiples(rng: Random, d: int) -> QuestionBody:
    if d == 1:
        k = rng.int(3, 9)
        x = k * rng.int(3, 12) if rng.chance(0.5) else k * rng.int(3, 12) + rng.int(1, k - 1)
        yes = x % k == 0
        return choice(f"Is {x} a multiple of {k}?", "Yes" if yes else "No", ["Yes", "No"], [
            step(f"{k} {TIMES} {x // k} = {x}, so yes." if yes
                 else f"{x} {DIV} {k} leaves a remainder of {x % k}, so no."),
        ])
    g = rng.int(2, 9)
    p = rng.int(2, 9)
    q = rng.int(2, 9)
    while gcd(p, q) != 1 or p == q:
        p = rng.int(2, 9)
        q = rng.int(2, 9)
    x = g * p
    y = g * q
    if d == 2:
        return numeric(f"What is the greatest common factor (GCF) of {x} and {y}?", g, [
            step(f"List factors or use primes: {x} = {g} {TIMES} {p}, {y} = {g} {TIMES} {q}."),
            step(f"{p} and {q} share no factor, so the GCF is {g}."),
        ])
    lc = lcm(x, y)
    return numeric(f"What is the least common multiple (LCM) of {x} and {y}?", lc, [
        step(f"GCF({x}, {y}) = {g}."),
        step("LCM = product ÷ GCF.", f"{x} {TIMES} {y} {DIV} {g} = {lc}"),
    ])


def _is_prime(x: int) -> bool:
    if x < 2:
        return False
    i = 2
    while i * i <= x:
        if x % i == 0:
            return False
        i += 1
    return True


@topic("prime-numbers", "Prime and composite numbers", "number-theory", (4, 6),
       "Recognise primes and find prime factors.")
def _prime_numbers(rng: Random, d: int) -> QuestionBody:
    if d <= 2:
        x = rng.int(2 if d == 1 else 30, 30 if d == 1 else 100)
        prime = _is_prime(x)
        witness = 0
        i = 2
        while i * i <= x:
            if x % i == 0:
                witness = i
                break
            i += 1
        return choice(f"Is {x} prime or composite?", "Prime" if prime else "Composite",
                      ["Prime", "Composite"], [
            step(f"{x} has exactly two factors, 1 and itself, so it is prime." if prime
                 else f"{x} = {witness} {TIMES} {x // witness if witness else 0}, so it has more than two factors: composite."),
        ])
    primes = [2, 3, 5, 7, 11, 13]
    x = 1
    used: List[int] = []
    count = rng.int(3, 4)
    for _ in range(count):
        p = rng.pick(primes)
        used.append(p)
        x *= p
    largest = max(used)
    return numeric(f"What is the largest prime factor of {format_int(x)}?", largest, [
        step("Divide by primes until only primes are left.",
             f"{format_int(x)} = {f' {TIMES} '.join(str(v) for v in sorted(used))}"),
        step(f"The largest is {largest}."),
    ])


@topic("integers", "Operations with negative numbers", "number-theory", (6, 7),
       "Add, subtract, multiply and divide positive and negative integers.")
def _integers(rng: Random, d: int) -> QuestionBody:
    x = rng.non_zero(-20, 20)
    y = rng.non_zero(-20, 20)

    def b(v: int) -> str:
        return f"({n(v)})" if v < 0 else n(v)

    if d == 1:
        return numeric(f"{n(x)} + {b(y)} = ?", x + y, [
            step("The signs are different: subtract the sizes and keep the sign of the larger one."
                 if x * y < 0
                 else "The signs are the same: add the sizes and keep the sign.", f"{n(x + y)}"),
        ])
    if d == 2:
        return numeric(f"{n(x)} {MINUS} {b(y)} = ?", x - y, [
            step("Subtracting a number is the same as adding its opposite.",
                 f"{n(x)} + {b(-y)} = {n(x - y)}"),
        ])
    p = rng.non_zero(-12, 12)
    q = rng.non_zero(-12, 12)
    if rng.chance(0.5):
        return numeric(f"{n(p)} {TIMES} {b(q)} = ?", p * q, [
            step("Same signs give a positive product." if p * q > 0
                 else "Different signs give a negative product.", n(p * q)),
        ])
    return numeric(f"{n(p * q)} {DIV} {b(q)} = ?", p, [
        step("Same signs give a positive quotient." if p > 0
             else "Different signs give a negative quotient.", n(p)),
    ])


@topic("exponents", "Exponents and powers", "number-theory", (6, 8),
       "Evaluate powers and use the laws of exponents.")
def _exponents(rng: Random, d: int) -> QuestionBody:
    if d == 1:
        b = rng.int(2, 12)
        e = rng.int(2, 3) if b <= 5 else 2
        return numeric(f"Evaluate {b}{'²' if e == 2 else '³'}.", b**e, [
            step(f"Multiply {b} by itself {e} times.", f"{f' {TIMES} '.join([str(b)] * e)} = {b**e}"),
        ])
    if d == 2:
        b = rng.pick([2, 3, 10])
        e = rng.int(3, 6) if b == 10 else rng.int(4, 8) if b == 2 else rng.int(3, 5)
        return numeric(f"Evaluate {b}^{e}.", b**e, [
            step(f"Multiply {e} copies of {b}.", f"{b}^{e} = {format_int(b**e)}"),
        ])
    p = rng.int(2, 9)
    q = rng.int(2, 9)
    kind = rng.int(0, 2)
    if kind == 0:
        return numeric(f"x^{p} {TIMES} x^{q} = x^n. What is n?", p + q, [
            step("When multiplying powers with the same base, add the exponents.", f"{p} + {q} = {p + q}"),
        ])
    if kind == 1:
        big = p + q
        return numeric(f"x^{big} {DIV} x^{q} = x^n. What is n?", p, [
            step("When dividing powers with the same base, subtract the exponents.", f"{big} {MINUS} {q} = {p}"),
        ])
    return numeric(f"(x^{p})^{q} = x^n. What is n?", p * q, [
        step("A power of a power: multiply the exponents.", f"{p} {TIMES} {q} = {p * q}"),
    ])


@topic("square-roots", "Square and cube roots", "number-theory", (7, 8),
       "Roots of perfect squares and cubes, and estimating roots.")
def _square_roots(rng: Random, d: int) -> QuestionBody:
    if d == 1:
        r = rng.int(2, 15)
        return numeric(f"√{r * r} = ?", r, [
            step(f"Which number times itself makes {r * r}?", f"{r} {TIMES} {r} = {r * r}"),
        ])
    if d == 2:
        r = rng.int(2, 10)
        return numeric(f"∛{r**3} = ?", r, [
            step(f"Which number used three times as a factor makes {r**3}?",
                 f"{r} {TIMES} {r} {TIMES} {r} = {r**3}"),
        ])
    low = rng.int(3, 11)
    x = rng.int(low * low + 1, (low + 1) * (low + 1) - 1)
    options = [f"{low - 1} and {low}", f"{low} and {low + 1}", f"{low + 1} and {low + 2}"]
    return choice(f"√{x} is between which two whole numbers?", f"{low} and {low + 1}", options, [
        step("Find the perfect squares on either side.",
             f"{low}² = {low * low} < {x} < {(low + 1) ** 2} = {low + 1}²"),
    ])


@topic("scientific-notation", "Scientific notation", "number-theory", (8, 9),
       "Write very large and very small numbers as a × 10ⁿ and calculate with them.")
def _scientific_notation(rng: Random, d: int) -> QuestionBody:
    if d == 1:
        lead = rng.int(11, 99)
        zeros = rng.int(2, 6)
        value = lead * 10**zeros
        exp = zeros + 1
        mant = js_str(lead / 10)
        return numeric(
            f"Write {format_int(value)} in scientific notation as {mant} {TIMES} 10^n. What is n?", exp, [
                step(f"Move the decimal point {exp} places to the left to get a number between 1 and 10.",
                     f"{format_int(value)} = {mant} {TIMES} 10^{exp}"),
            ])
    if d == 2:
        lead = rng.int(11, 99)
        places = rng.int(2, 5)
        text = f"0.{'0' * (places - 1)}{lead}"
        exp = -places
        mant = js_str(lead / 10)
        return numeric(
            f"Write {text} in scientific notation as {mant} {TIMES} 10^n. What is n?", exp, [
                step(f"Move the decimal point {places} places to the right, so the exponent is negative.",
                     f"{text} = {mant} {TIMES} 10^{exp}"),
            ])
    p = rng.int(1, 4)
    q = rng.int(1, 2)
    e1 = rng.int(2, 8)
    e2 = rng.int(2, 8)
    return numeric(
        f"({p} {TIMES} 10^{e1}) {TIMES} ({q} {TIMES} 10^{e2}) = {p * q} {TIMES} 10^n. What is n?", e1 + e2, [
            step("Multiply the numbers and add the exponents.",
                 f"{p} {TIMES} {q} = {p * q},  10^{e1} {TIMES} 10^{e2} = 10^{e1 + e2}"),
        ])
