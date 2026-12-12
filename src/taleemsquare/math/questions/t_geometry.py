"""Geometry, measurement, statistics and probability topics."""

# ruff: noqa: E501
from __future__ import annotations

import math
from typing import Dict, List, Tuple

from ..._jsnum import to_fixed
from ..._rng import Random
from ..fmt import format_number, round_to
from ..rational import format_fraction, rat
from ._define import registrar
from .helpers import n, numeric, pn, step
from .models import QuestionBody, Topic

TOPICS: List[Topic] = []
topic = registrar(TOPICS)

MINUS = "−"
TIMES = "×"
DIV = "÷"

TRIPLES: List[Tuple[int, int, int]] = [
    (3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25), (6, 8, 10), (9, 12, 15), (20, 21, 29), (9, 40, 41),
]


def show(x: float, p: int = 2) -> str:
    return format_number(x, p)


def clock(minutes: int) -> str:
    m = ((minutes % 1440) + 1440) % 1440
    h24 = m // 60
    minute = m % 60
    suffix = "AM" if h24 < 12 else "PM"
    h12 = 12 if h24 % 12 == 0 else h24 % 12
    return f"{h12}:{minute:02d} {suffix}"


@topic("elapsed-time", "Telling time and elapsed time", "measurement", (2, 4),
       "Find end times and durations on a 12-hour clock.")
def _elapsed_time(rng: Random, d: int) -> QuestionBody:
    start_h = rng.int(7, 17)
    start_m = rng.pick([0, 30] if d == 1 else [0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55])
    start = start_h * 60 + start_m
    dur = rng.pick([30, 60, 90, 120]) if d == 1 else rng.int(2, 18 if d == 2 else 40) * 5
    if d == 3 and rng.chance(0.5):
        return numeric(
            f"A film starts at {clock(start)} and ends at {clock(start + dur)}. How many minutes long is it?",
            dur, [step("Count on to the next hour, then whole hours, then the minutes left.",
                       f"{dur // 60} h {dur % 60} min = {dur} minutes")])
    hours = dur // 60
    mins = dur % 60
    hours_text = f"{hours} hour{'s' if hours > 1 else ''}" if hours else ""
    dur_text = f"{hours_text}{' ' if hours and mins else ''}{f'{mins} minutes' if mins else ''}"
    return QuestionBody(
        prompt=f"A lesson starts at {clock(start)} and lasts {dur_text}. What time does it end?",
        answer=clock(start + dur),
        kind="time",
        solution=[step(f"Count on {dur_text} from the start time.",
                       f"{clock(start)} + {dur_text} = {clock(start + dur)}")],
        hint="Write the time like 4:15 PM.",
    )


_METRIC = [("m", "cm", 100), ("km", "m", 1000), ("kg", "g", 1000), ("L", "mL", 1000), ("cm", "mm", 10)]
_CUSTOMARY = [("ft", "in", 12), ("yd", "ft", 3), ("lb", "oz", 16), ("gal", "qt", 4), ("hours", "minutes", 60)]


@topic("unit-conversion", "Converting units of measure", "measurement", (4, 6),
       "Convert metric and US customary units of length, mass, capacity and time.")
def _unit_conversion(rng: Random, d: int) -> QuestionBody:
    frm, to, f = rng.pick(_CUSTOMARY if d == 2 else _METRIC)
    if d == 3:
        big = round_to(rng.int(11, 99) / 10, 1)
        return numeric(f"{format_number(big, 2)} {frm} = __ {to}", round_to(big * f, 4), [
            step(f"1 {frm} = {f} {to}, so multiply by {f}.",
                 f"{format_number(big, 2)} {TIMES} {f} = {format_number(big * f, 4)}"),
        ])
    k = rng.int(2, 12)
    if rng.chance(0.5):
        return numeric(f"{k} {frm} = __ {to}", k * f, [
            step(f"1 {frm} = {f} {to}. Multiply.", f"{k} {TIMES} {f} = {k * f}"),
        ])
    return numeric(f"{k * f} {to} = __ {frm}", k, [
        step(f"{f} {to} = 1 {frm}. Divide.", f"{k * f} {DIV} {f} = {k}"),
    ])


@topic("perimeter", "Perimeter", "geometry", (3, 4),
       "Find the perimeter of rectangles, squares and polygons, and missing sides.")
def _perimeter(rng: Random, d: int) -> QuestionBody:
    length = rng.int(3, 20)
    w = rng.int(2, length)
    if d == 1:
        return numeric(f"A rectangle is {length} cm long and {w} cm wide. What is its perimeter in cm?",
                       2 * (length + w),
                       [step("Add all four sides.", f"{length} + {w} + {length} + {w} = {2 * (length + w)}")])
    if d == 2:
        sides = [rng.int(2, 15) for _ in range(rng.int(5, 6))]
        total = sum(sides)
        shape = "pentagon" if len(sides) == 5 else "hexagon"
        return numeric(f"A {shape} has sides {' m, '.join(str(s) for s in sides)} m. What is its perimeter in m?",
                       total,
                       [step("Add the lengths of all the sides.", f"{' + '.join(str(s) for s in sides)} = {total}")])
    return numeric(
        f"A rectangle has a perimeter of {2 * (length + w)} cm and a length of {length} cm. What is its width in cm?",
        w, [
            step("Half the perimeter is length + width.", f"{2 * (length + w)} {DIV} 2 = {length + w}"),
            step("Subtract the length.", f"{length + w} {MINUS} {length} = {w}"),
        ])


@topic("area-rectangles", "Area of rectangles and composite shapes", "geometry", (3, 5),
       "Area of rectangles and squares, missing sides and L-shapes.")
def _area_rectangles(rng: Random, d: int) -> QuestionBody:
    length = rng.int(3, 15)
    w = rng.int(2, 12)
    if d == 1:
        return numeric(f"What is the area of a rectangle {length} m by {w} m, in square metres?", length * w,
                       [step("Area = length × width.", f"{length} {TIMES} {w} = {length * w} m²")])
    if d == 2:
        return numeric(
            f"A rectangle has an area of {length * w} cm² and a width of {w} cm. What is its length in cm?",
            length, [step("Divide the area by the width.", f"{length * w} {DIV} {w} = {length}")])
    cut_l = rng.int(1, length - 1)
    cut_w = rng.int(1, w - 1)
    area = length * w - cut_l * cut_w
    return numeric(
        f"An L-shaped room is a {length} m by {w} m rectangle with a {cut_l} m by {cut_w} m rectangle cut out of one corner. What is its area in m²?",
        area, [
            step("Find the big rectangle's area.", f"{length} {TIMES} {w} = {length * w}"),
            step("Subtract the cut-out.", f"{length * w} {MINUS} {cut_l} {TIMES} {cut_w} = {area}"),
        ])


@topic("area-triangles-parallelograms", "Area of triangles, parallelograms and trapezoids", "geometry", (6, 7),
       "Use base and perpendicular height to find areas.")
def _area_triangles(rng: Random, d: int) -> QuestionBody:
    b = rng.int(2, 20)
    h = rng.int(2, 16)
    if d == 1:
        return numeric(f"A parallelogram has base {b} cm and height {h} cm. What is its area in cm²?", b * h,
                       [step("Area = base × height.", f"{b} {TIMES} {h} = {b * h}")])
    if d == 2:
        return numeric(f"A triangle has base {b} cm and height {h} cm. What is its area in cm²?", (b * h) / 2,
                       [step("Area = ½ × base × height.", f"½ {TIMES} {b} {TIMES} {h} = {show((b * h) / 2)}")])
    top = rng.int(2, 14)
    area = ((b + top) * h) / 2
    return numeric(
        f"A trapezoid has parallel sides {top} cm and {b} cm and height {h} cm. What is its area in cm²?", area,
        [step("Area = ½ × (a + b) × h.", f"½ {TIMES} ({top} + {b}) {TIMES} {h} = {show(area)}")])


@topic("circles", "Circumference and area of circles", "geometry", (7, 8),
       "Use π ≈ 3.14 to find circumference and area.")
def _circles(rng: Random, d: int) -> QuestionBody:
    r = rng.int(1, 15)
    pi = 3.14
    if d == 1:
        c = round_to(2 * pi * r, 4)
        return numeric(f"Use π ≈ 3.14. What is the circumference of a circle with radius {r} cm?", c,
                       [step("Circumference = 2πr.", f"2 {TIMES} 3.14 {TIMES} {r} = {show(c)}")], tolerance=0.01)
    if d == 2:
        area = round_to(pi * r * r, 4)
        return numeric(f"Use π ≈ 3.14. What is the area of a circle with radius {r} cm?", area,
                       [step("Area = πr².", f"3.14 {TIMES} {r}² = {show(area)}")], tolerance=0.01)
    dia = 2 * r
    area = round_to(pi * r * r, 4)
    return numeric(
        f"Use π ≈ 3.14. A circular rug has a diameter of {dia} ft. What is its area in ft²?", area, [
            step("Halve the diameter to get the radius.", f"r = {dia} {DIV} 2 = {r}"),
            step("Area = πr².", f"3.14 {TIMES} {r}² = {show(area)}"),
        ], tolerance=0.01)


@topic("volume", "Volume of prisms and cylinders", "geometry", (5, 8),
       "Volume of rectangular prisms, cubes and cylinders.")
def _volume(rng: Random, d: int) -> QuestionBody:
    if d == 1:
        length = rng.int(2, 10)
        w = rng.int(2, 10)
        h = rng.int(2, 10)
        return numeric(f"A box is {length} cm long, {w} cm wide and {h} cm high. What is its volume in cm³?",
                       length * w * h,
                       [step("Volume = length × width × height.",
                             f"{length} {TIMES} {w} {TIMES} {h} = {length * w * h}")])
    if d == 2:
        length = rng.int(2, 10)
        w = rng.int(2, 10)
        h = rng.int(2, 10)
        return numeric(
            f"A box has a volume of {length * w * h} cm³. It is {length} cm long and {w} cm wide. How high is it in cm?",
            h, [step("Divide the volume by the area of the base.", f"{length * w * h} {DIV} ({length} {TIMES} {w}) = {h}")])
    r = rng.int(1, 10)
    h = rng.int(2, 20)
    v = round_to(3.14 * r * r * h, 4)
    return numeric(
        f"Use π ≈ 3.14. What is the volume of a cylinder with radius {r} cm and height {h} cm, in cm³?", v,
        [step("Volume = πr²h.", f"3.14 {TIMES} {r}² {TIMES} {h} = {show(v)}")], tolerance=0.01)


@topic("pythagorean-theorem", "Pythagorean theorem", "geometry", (8, 9),
       "Find a missing side of a right triangle.")
def _pythagorean(rng: Random, d: int) -> QuestionBody:
    if d == 3:
        p = rng.int(2, 12)
        q = rng.int(2, 12)
        c = round_to(math.sqrt(p * p + q * q), 1)
        return numeric(f"A right triangle has legs {p} m and {q} m. Find the hypotenuse to 1 decimal place.", c, [
            step("c² = a² + b².", f"{p}² + {q}² = {p * p + q * q}"),
            step("Take the square root and round.", f"√{p * p + q * q} ≈ {show(c, 1)}"),
        ], tolerance=0.05)
    x, y, z = rng.pick(TRIPLES)
    k = rng.int(1, 2)
    a, b, c = x * k, y * k, z * k
    if d == 1:
        return numeric(f"A right triangle has legs {a} cm and {b} cm. How long is the hypotenuse in cm?", c, [
            step("c² = a² + b².", f"{a}² + {b}² = {a * a + b * b}"),
            step("Take the square root.", f"√{a * a + b * b} = {c}"),
        ])
    return numeric(f"A right triangle has hypotenuse {c} cm and one leg {a} cm. How long is the other leg in cm?", b, [
        step("b² = c² − a².", f"{c}² {MINUS} {a}² = {c * c - a * a}"),
        step("Take the square root.", f"√{c * c - a * a} = {b}"),
    ])


@topic("angles", "Angles", "geometry", (4, 8),
       "Complementary, supplementary and vertical angles, and angles in a triangle.")
def _angles(rng: Random, d: int) -> QuestionBody:
    if d == 1:
        comp = rng.chance(0.5)
        x = rng.int(10, 80 if comp else 170)
        total = 90 if comp else 180
        name = "complementary" if comp else "supplementary"
        return numeric(f"Two angles are {name}. One is {x}°. What is the other, in degrees?", total - x, [
            step(f"{name.capitalize()} angles add to {total}°.", f"{total} {MINUS} {x} = {total - x}"),
        ])
    if d == 2:
        p = rng.int(20, 100)
        q = rng.int(20, 160 - p)
        return numeric(f"Two angles of a triangle are {p}° and {q}°. What is the third angle, in degrees?",
                       180 - p - q,
                       [step("The angles in a triangle add to 180°.", f"180 {MINUS} {p} {MINUS} {q} = {180 - p - q}")])
    x = rng.int(5, 25)
    k = rng.int(2, 4)
    c = rng.int(1, 20)
    ang = k * x + c
    return numeric(f"Two vertical angles measure ({k}x + {c})° and {ang}°. What is x?", x, [
        step("Vertical angles are equal.", f"{k}x + {c} = {ang}"),
        step("Solve.", f"x = ({ang} {MINUS} {c}) {DIV} {k} = {x}"),
    ])


@topic("distance-midpoint", "Distance and midpoint", "geometry", (8, 10),
       "Distance between two points and the midpoint of a segment.")
def _distance_midpoint(rng: Random, d: int) -> QuestionBody:
    x1 = rng.int(-8, 8)
    y1 = rng.int(-8, 8)
    if d == 1:
        x2 = x1 + 2 * rng.int(-5, 5)
        y2 = y1 + 2 * rng.int(-5, 5)
        mx_ = (x1 + x2) // 2
        my_ = (y1 + y2) // 2
        return QuestionBody(
            prompt=f"What is the midpoint of ({x1}, {y1}) and ({x2}, {y2})?".replace("-", MINUS),
            answer=f"({mx_}, {my_})",
            kind="pair",
            solution=[step("Average the x-coordinates and the y-coordinates.",
                           f"(({n(x1)} + {pn(x2)}) {DIV} 2, ({n(y1)} + {pn(y2)}) {DIV} 2) = ({n(mx_)}, {n(my_)})")],
            hint="Type the point like (3, -2).",
        )
    a, b, c = rng.pick(TRIPLES)
    sx = 1 if rng.chance(0.5) else -1
    sy = 1 if rng.chance(0.5) else -1
    x2 = x1 + sx * a
    y2 = y1 + sy * b
    return numeric(
        f"What is the distance between ({x1}, {y1}) and ({x2}, {y2})?".replace("-", MINUS), c, [
            step("Find the horizontal and vertical changes.", f"Δx = {a}, Δy = {b}"),
            step("Use d = √(Δx² + Δy²).", f"√({a * a} + {b * b}) = {c}"),
        ])


@topic("mean-median-mode-range", "Mean, median, mode and range", "statistics-and-probability", (6, 7),
       "Find measures of centre and spread for a small data set.")
def _mean_median_mode_range(rng: Random, d: int) -> QuestionBody:
    size = 5 if d == 1 else 6 if d == 2 else 7
    data = [rng.int(1, 30) for _ in range(size)]
    if d >= 2:
        data[rng.int(0, size - 1)] = data[0]
    which = rng.pick(["median", "range", "mean"] if d == 1 else ["mean", "median", "mode", "range"])
    if which == "mode":
        # Distinct values plus one value repeated, so there is exactly one mode.
        pool = rng.shuffle([k + 1 for k in range(30)])[: size - 2]
        mode = pool[0]
        data = rng.shuffle([*pool, mode, mode])
    if which == "mean":
        # Build data around a whole-number mean so the answer is exact.
        target = rng.int(8, 25)
        for _attempt in range(50):
            head = [rng.int(max(1, target - 8), target + 8) for _ in range(size - 1)]
            last = target * size - sum(head)
            if 1 <= last <= 40:
                data = rng.shuffle([*head, last])
                break
    ordered = sorted(data)
    total = sum(data)
    listing = ", ".join(str(v) for v in data)
    if which == "mean":
        return numeric(f"Find the mean of: {listing}", total / len(data), [
            step("Add the values.", f"{' + '.join(str(v) for v in data)} = {total}"),
            step(f"Divide by {len(data)}.", f"{total} {DIV} {len(data)} = {show(total / len(data), 4)}"),
        ])
    if which == "range":
        return numeric(f"Find the range of: {listing}", ordered[-1] - ordered[0], [
            step("Range = largest − smallest.", f"{ordered[-1]} {MINUS} {ordered[0]} = {ordered[-1] - ordered[0]}"),
        ])
    if which == "median":
        mid = len(ordered) // 2
        med = ordered[mid] if len(ordered) % 2 else (ordered[mid - 1] + ordered[mid]) / 2
        return numeric(f"Find the median of: {listing}", med, [
            step("Order the values.", ", ".join(str(v) for v in ordered)),
            step("Take the middle value." if len(ordered) % 2 else "Average the two middle values.", show(med, 4)),
        ])
    counts: Dict[int, int] = {}
    for v in data:
        counts[v] = counts.get(v, 0) + 1
    best, times = sorted(counts.items(), key=lambda kv: -kv[1])[0]
    return numeric(f"Find the mode of: {listing}", best, [
        step("The mode is the value that appears most often.", f"{best} appears {times} times."),
    ])


@topic("probability", "Probability", "statistics-and-probability", (7, 8),
       "Probability of single events and of independent events, as fractions.")
def _probability(rng: Random, d: int) -> QuestionBody:
    colours = ["red", "blue", "green", "yellow"]
    counts = [rng.int(1, 9) for _ in colours[: 2 if d == 1 else 3]]
    total = sum(counts)
    i = rng.int(0, len(counts) - 1)
    desc = ", ".join(f"{c} {colours[k]}" for k, c in enumerate(counts))
    if d <= 2:
        p = rat(counts[i], total)
        return QuestionBody(
            prompt=f"A bag has {desc} marbles. One marble is picked at random. What is the probability it is {colours[i]}? (Give a fraction in simplest form.)",
            answer=format_fraction(p),
            kind="fraction",
            form="simplest",
            solution=[
                step("Probability = favourable outcomes ÷ total outcomes.", f"{counts[i]}/{total}"),
                step("Simplify.", format_fraction(p)),
            ],
        )
    p = rat(counts[i] ** 2, total * total)
    return QuestionBody(
        prompt=f"A bag has {desc} marbles. A marble is picked, put back, and a second marble is picked. What is the probability both are {colours[i]}? (Simplest form.)",
        answer=format_fraction(p),
        kind="fraction",
        form="simplest",
        solution=[
            step("The picks are independent, so multiply the probabilities.",
                 f"{counts[i]}/{total} {TIMES} {counts[i]}/{total} = {counts[i] ** 2}/{total * total}"),
            step("Simplify.", format_fraction(p)),
        ],
    )


_SHAPES: List[Tuple[str, int]] = [
    ("triangle", 3), ("square", 4), ("rectangle", 4), ("pentagon", 5), ("hexagon", 6), ("octagon", 8),
]


@topic("shapes-properties", "Properties of 2D shapes", "geometry", (1, 3),
       "Count sides and corners of common 2D shapes.")
def _shapes_properties(rng: Random, d: int) -> QuestionBody:
    pool = _SHAPES[:3] if d == 1 else _SHAPES
    name, sides = rng.pick(pool)
    if d == 3:
        n2, s2 = rng.pick(_SHAPES)
        return numeric(f"How many sides do a {name} and a {n2} have altogether?", sides + s2, [
            step(f"A {name} has {sides} sides and a {n2} has {s2}.", f"{sides} + {s2} = {sides + s2}"),
        ])
    ask_corners = rng.chance(0.5)
    return numeric(
        f"How many {'corners (vertices)' if ask_corners else 'sides'} does a {name} have?", sides,
        [step(f"A {name} has {sides} straight sides and {sides} corners.")])


@topic("money", "Money and change", "measurement", (2, 4),
       "Add prices and work out change (any dollar or pound currency).")
def _money(rng: Random, d: int) -> QuestionBody:
    if d == 1:
        p = rng.int(1, 9)
        q = rng.int(1, 9)
        return numeric(f"A pencil costs {p} dollars and a ruler costs {q} dollars. How many dollars do they cost together?",
                       p + q, [step("Add the prices.", f"{p} + {q} = {p + q}")])
    cents = rng.int(1, 19) * 5 if d == 2 else rng.int(101, 999)
    paid = 100 if d == 2 else math.ceil(cents / 500) * 500
    change = paid - cents

    def fmt(c: int) -> str:
        return f"${to_fixed(c / 100, 2)}"

    return numeric(
        f"Something costs {fmt(cents)}. You pay with {fmt(paid)}. How much change do you get, in dollars?",
        round_to(change / 100, 2), [
            step("Subtract the cost from the amount paid.", f"{fmt(paid)} {MINUS} {fmt(cents)} = {fmt(change)}"),
        ], accept=[fmt(change)])


