"""Command line interface: ``taleemsquare worksheet | solve | topics | plan | question | check | passage``."""

from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from . import __version__
from .curriculum import (
    SYSTEMS,
    PlanOptionsError,
    create_learning_plan,
    find_grade,
    resolve_system,
    topics_for_grade_level,
)
from .curriculum import TOPIC_MAP as CURRICULUM
from .english import PASSAGES, get_passage, passage_questions, passage_text
from .math import (
    TOPICS,
    CalcResult,
    CalculatorInputError,
    UnknownTopicError,
    calculators,
    check_answer,
    question_from_id,
)
from .worksheets import WorksheetOptionsError, create_worksheet, worksheet_from_id

PROG = "taleemsquare"

EPILOG = (
    "Free and open source (MIT code, CC BY 4.0 content). No network calls, no tracking.\n"
    "Built by TaleemSquare, live one-to-one online math and English tutoring: https://taleemsquare.com"
)

_LEVELS = {"1": 1, "easy": 1, "2": 2, "medium": 2, "3": 3, "hard": 3, "mixed": "mixed"}


class CliError(Exception):
    """A problem with the command line input (shown without a traceback)."""


# ------------------------------------------------------------------------------ solve


def _num(text: str) -> float:
    try:
        value = float(text)
    except ValueError:
        raise CliError(f'"{text}" is not a number') from None
    return int(value) if value == int(value) and "." not in text and "e" not in text.lower() else value


def _opt(text: str) -> Optional[float]:
    return None if text in ("?", "x", "X", "_", "none") else _num(text)


def _ints(items: Sequence[str]) -> List[int]:
    out = []
    for t in items:
        v = _num(t)
        out.append(int(v))
    return out


_OPS = {
    "+": "+", "plus": "+", "add": "+", "-": "-", "minus": "-", "sub": "-",
    "x": "×", "X": "×", "*": "×", "times": "×", "mul": "×", "×": "×",
    "/": "÷", ":": "÷", "div": "÷", "divide": "÷", "÷": "÷", "−": "-",
}


def _fraction(a: List[str]) -> CalcResult:
    if len(a) == 1:
        m = re.match(r"^\s*(.+?)\s+([+\-x*×÷:/])\s+(.+?)\s*$", a[0])
        if not m:
            raise CliError('Write it like: solve fraction 3/4 + 1/6   (use "x" or quotes for multiply)')
        a = [m.group(1), m.group(2), m.group(3)]
    if len(a) != 3 or a[1] not in _OPS:
        raise CliError('Write it like: solve fraction 3/4 + 1/6   (operators: + - x /)')
    return calculators.fraction_calculator(a[0], _OPS[a[1]], a[2])


def _need(a: List[str], count: int, usage: str) -> None:
    if len(a) != count:
        raise CliError(f"Usage: taleemsquare solve {usage}")


def _shape(fn: Callable[..., CalcResult], a: List[str], usage: str) -> CalcResult:
    if not a:
        raise CliError(f"Usage: taleemsquare solve {usage}")
    kind, values = a[0], [_num(v) for v in a[1:]]
    names = {
        ("area", "rectangle"): ["length", "width"], ("area", "square"): ["side"],
        ("area", "triangle"): ["base", "height"], ("area", "circle"): ["radius"],
        ("area", "trapezoid"): ["a", "b", "height"], ("area", "parallelogram"): ["base", "height"],
        ("perimeter", "rectangle"): ["length", "width"], ("perimeter", "square"): ["side"],
        ("perimeter", "triangle"): ["a", "b", "c"], ("perimeter", "circle"): ["radius"],
        ("volume", "rectangular-prism"): ["length", "width", "height"], ("volume", "cube"): ["side"],
        ("volume", "cylinder"): ["radius", "height"], ("volume", "cone"): ["radius", "height"],
        ("volume", "sphere"): ["radius"],
    }
    key = (fn.__name__, kind)
    if key not in names or len(values) != len(names[key]):
        options = ", ".join(f"{k[1]} ({' '.join(v)})" for k, v in names.items() if k[0] == fn.__name__)
        raise CliError(f"Usage: taleemsquare solve {usage}\n  shapes: {options}")
    return fn(kind, **dict(zip(names[key], values)))


def _line_args(a: List[str]) -> CalcResult:
    _need(a, 4, "line X1 Y1 X2 Y2")
    x1, y1, x2, y2 = _ints(a)
    return calculators.line_through_points(x1, y1, x2, y2)


def _linear(a: List[str]) -> CalcResult:
    if len(a) == 3:
        a = [a[0], a[1], "0", a[2]]
    _need(a, 4, "linear A B C D   (solves Ax + B = Cx + D; or: linear A B D)")
    return calculators.solve_linear(a[0], a[1], a[2], a[3])


_SOLVERS: Dict[str, Tuple[str, Callable[[List[str]], CalcResult]]] = {
    "fraction": ("3/4 + 1/6", _fraction),
    "simplify": ("18/24", lambda a: (_need(a, 1, "simplify 18/24"), calculators.simplify_fraction(a[0]))[1]),
    "mixed-to-improper": ("2 3/4", lambda a: calculators.mixed_to_improper(" ".join(a))),
    "improper-to-mixed": ("11/4", lambda a: (_need(a, 1, "improper-to-mixed 11/4"), calculators.improper_to_mixed(a[0]))[1]),
    "to-decimal": ("3/8", lambda a: calculators.fraction_to_decimal(" ".join(a))),
    "to-fraction": ("0.375", lambda a: (_need(a, 1, "to-fraction 0.375"), calculators.decimal_to_fraction(a[0]))[1]),
    "linear": ("2 3 0 11", _linear),
    "system": ("A1 B1 C1 A2 B2 C2", lambda a: (_need(a, 6, "system A1 B1 C1 A2 B2 C2"), calculators.solve_system(*_ints(a)))[1]),
    "line": ("X1 Y1 X2 Y2", _line_args),
    "quadratic": ("1 -3 2", lambda a: (_need(a, 3, "quadratic A B C"), calculators.solve_quadratic(*[_num(v) for v in a]))[1]),
    "area": ("rectangle 3 4", lambda a: _shape(calculators.area, a, "area rectangle 3 4")),
    "perimeter": ("rectangle 3 4", lambda a: _shape(calculators.perimeter, a, "perimeter rectangle 3 4")),
    "volume": ("cylinder 2 5", lambda a: _shape(calculators.volume, a, "volume cylinder 2 5")),
    "pythagorean": ("3 4 ?", lambda a: (_need(a, 3, "pythagorean 3 4 ?   (? marks the unknown side)"), calculators.pythagorean(*[_opt(v) for v in a]))[1]),
    "stats": ("2 4 4 4 5 5 7 9", lambda a: calculators.describe_data([_num(v) for v in a])),
    "stddev": ("2 4 4 4 5 5 7 9", lambda a: calculators.standard_deviation([_num(v) for v in a])),
    "percent-of": ("15 80", lambda a: (_need(a, 2, "percent-of 15 80"), calculators.percent_of(_num(a[0]), _num(a[1])))[1]),
    "what-percent": ("15 60", lambda a: (_need(a, 2, "what-percent 15 60"), calculators.what_percent(_num(a[0]), _num(a[1])))[1]),
    "percent-change": ("50 75", lambda a: (_need(a, 2, "percent-change 50 75"), calculators.percent_change(_num(a[0]), _num(a[1])))[1]),
    "ratio": ("12 18", lambda a: calculators.simplify_ratio(*_ints(a))),
    "proportion": ("1 2 3 ?", lambda a: (_need(a, 4, "proportion 1 2 3 ?   (a/b = c/d, ? marks the unknown)"), calculators.solve_proportion(*[_opt(v) for v in a]))[1]),
    "unit-rate": ("150 3 hour", lambda a: calculators.unit_rate(_num(a[0]), _num(a[1]), a[2] if len(a) > 2 else "unit") if len(a) >= 2 else (_ for _ in ()).throw(CliError("Usage: taleemsquare solve unit-rate AMOUNT UNITS [LABEL]"))),
    "ratio-to-fraction": ("3 12", lambda a: (_need(a, 2, "ratio-to-fraction 3 12"), calculators.ratio_to_fraction(*_ints(a)))[1]),
    "convert": ("5 km mi", lambda a: (_need(a, 3, "convert 5 km mi"), calculators.convert_units(_num(a[0]), a[1], a[2]))[1]),
    "c-to-f": ("37", lambda a: (_need(a, 1, "c-to-f 37"), calculators.celsius_to_fahrenheit(_num(a[0])))[1]),
    "f-to-c": ("98.6", lambda a: (_need(a, 1, "f-to-c 98.6"), calculators.fahrenheit_to_celsius(_num(a[0])))[1]),
    "probability": ("3 10", lambda a: (_need(a, 2, "probability FAVOURABLE TOTAL"), calculators.simple_probability(*_ints(a)))[1]),
    "combinations": ("5 2", lambda a: (_need(a, 2, "combinations N R"), calculators.combinations(*_ints(a)))[1]),
    "permutations": ("5 2", lambda a: (_need(a, 2, "permutations N R"), calculators.permutations(*_ints(a)))[1]),
    "trig": ("sin 30 [deg|rad]", lambda a: calculators.trig_value(a[0], _num(a[1]), a[2] if len(a) > 2 else "deg") if len(a) >= 2 else (_ for _ in ()).throw(CliError("Usage: taleemsquare solve trig sin 30 [deg|rad]"))),
    "right-triangle": ("30 hypotenuse 10", lambda a: (_need(a, 3, "right-triangle ANGLE opposite|adjacent|hypotenuse LENGTH"), calculators.solve_right_triangle(_num(a[0]), a[1], _num(a[2])))[1]),
}


def _cmd_solve(args: argparse.Namespace) -> int:
    if args.calculator is None or args.calculator == "list":
        print("Calculators (taleemsquare solve NAME ...):")
        for name, (example, _fn) in _SOLVERS.items():
            print(f"  {name:<18} e.g. taleemsquare solve {name} {example}")
        return 0
    name = args.calculator.lower().replace("_", "-")
    if name not in _SOLVERS:
        raise CliError(f'Unknown calculator "{args.calculator}". Run "taleemsquare solve list" to see them all.')
    result = _SOLVERS[name][1](list(args.values))
    if args.json:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(result.explain())
    return 0


# --------------------------------------------------------------------------- worksheet


def _text_sheet(ws: Any, answers: bool) -> str:
    lines = [f"{ws.title}  ({ws.subtitle})", f"Worksheet ID: {ws.id}", ""]
    for i, q in enumerate(ws.questions, 1):
        lines.append(f"{i:>2}. {q.prompt}")
        if q.kind == "choice" and q.choices:
            lines.append("      " + "   ".join(f"({chr(65 + k)}) {c}" for k, c in enumerate(q.choices)))
    if answers:
        lines += ["", "Answers"]
        lines += [f"{i:>2}. {q.answer}" for i, q in enumerate(ws.questions, 1)]
    return "\n".join(lines)


def _cmd_worksheet(args: argparse.Namespace) -> int:
    level = _LEVELS.get(str(args.level).lower())
    if level is None:
        raise CliError('--level must be 1, 2, 3, easy, medium, hard or mixed')
    seed: Any = args.seed
    if seed is not None and re.fullmatch(r"[0-9]+", seed):
        seed = int(seed)
    if args.from_id:
        ws = worksheet_from_id(args.from_id, title=args.title, subtitle=args.subtitle)
    else:
        topics = [t for chunk in (args.topic or []) for t in chunk.split(",") if t]
        if not topics:
            raise CliError("Choose a topic with --topic (see: taleemsquare topics --practice)")
        ws = create_worksheet(topics, args.count, seed, level, args.title, args.subtitle)
    options = dict(
        paper=args.paper,
        columns=args.columns,
        include_answer_key=not args.no_answer_key,
        include_solutions=args.solutions,
        show_name_line=not args.no_name_line,
        footer_text=args.footer_text,
        footer_url=args.footer_url,
    )
    wrote = False
    if args.pdf:
        ws.save_pdf(args.pdf, **options)
        print(f"Wrote {args.pdf}", file=sys.stderr)
        wrote = True
    if args.html:
        ws.save_html(args.html, **options)
        print(f"Wrote {args.html}", file=sys.stderr)
        wrote = True
    if wrote:
        print(f"Worksheet ID: {ws.id}  (taleemsquare worksheet --from-id {ws.id} prints it again)")
    else:
        print(_text_sheet(ws, answers=not args.no_answer_key))
    return 0


# ----------------------------------------------------------------------------- topics


def _cmd_topics(args: argparse.Namespace) -> int:
    if args.practice:
        rows = [(t.id, t.title, f"{t.grades[0]}-{t.grades[1]}") for t in TOPICS]
        if args.json:
            print(json.dumps([{"id": a, "title": b, "us_grades": c} for a, b, c in rows], indent=2))
        else:
            print(f"{len(rows)} practice topics (use with: taleemsquare worksheet --topic ID)")
            for tid, title, grades in rows:
                print(f"  {tid:<34} US grades {grades:<6} {title}")
        return 0
    system = resolve_system(args.country) if args.country else "us"
    subject = args.subject
    if args.grade is None:
        topics = [t for t in CURRICULUM if subject in (None, t.subject)]
        header = f"{len(topics)} topics"
    else:
        level = find_grade(system, args.grade)
        if level is None:
            raise CliError(f'Unknown grade "{args.grade}" in {SYSTEMS[system].name}. '
                           f'Try one of: {", ".join(g.code for g in SYSTEMS[system].grades)}')
        topics = topics_for_grade_level(system, level.code, subject)
        header = (f"{SYSTEMS[system].name}: {level.label} (typical age {level.typical_age_start}, "
                  f"US Grade {level.us_grade_by_age} equivalent). {len(topics)} topics")
    if args.json:
        print(json.dumps([
            {
                "id": t.id, "subject": t.subject, "title": t.title, "strand": t.strand,
                "us_grades": list(t.us_grades), "ccss": list(t.ccss),
                "prerequisites": list(t.prerequisites),
                "placement": {"system": system, "from": t.placements[system].from_grade,
                              "to": t.placements[system].to_grade},
                "practice": t.has_practice,
            } for t in topics], ensure_ascii=False, indent=2))
        return 0
    print(header)
    for t in topics:
        p = t.placements[system]
        span = p.from_grade if p.from_grade == p.to_grade else f"{p.from_grade} to {p.to_grade}"
        mark = "*" if t.has_practice else " "
        print(f" {mark} {t.id:<34} {t.subject:<8} {span:<28} {t.title}")
    print("\n* = practice questions available (taleemsquare worksheet --topic ID)")
    if system != "us":
        print("Non-US placements are age-equivalent estimates, not quotations of those curricula.")
    return 0


# ------------------------------------------------------------------------------- plan


def _cmd_plan(args: argparse.Namespace) -> int:
    subjects = [s.strip() for s in args.subjects.split(",") if s.strip()]
    try:
        plan = create_learning_plan(
            system=args.country, grade=args.grade, subjects=subjects, weeks=args.weeks,
            days_per_week=args.days, minutes_per_session=args.minutes, start_date=args.start,
            review_every=args.review_every, include_review=not args.no_review,
        )
    except PlanOptionsError as exc:
        raise CliError(str(exc)) from exc
    if args.csv:
        with open(args.csv, "w", encoding="utf-8", newline="") as fh:
            fh.write(plan.to_csv())
        print(f"Wrote {args.csv}", file=sys.stderr)
    if args.ics:
        try:
            text = plan.to_ics(start_time=args.time)
        except PlanOptionsError as exc:
            raise CliError(f"{exc} (use --start YYYY-MM-DD)") from exc
        with open(args.ics, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
        print(f"Wrote {args.ics}", file=sys.stderr)
    if args.json:
        print(json.dumps(plan.to_dict(), ensure_ascii=False, indent=2))
    elif not (args.csv or args.ics):
        print(plan.title)
        for w in plan.weeks:
            print(f"  Week {w.week}{' (' + w.start_date + ')' if w.start_date else ''}: {w.focus}")
        print("\n" + plan.disclaimer)
    return 0


# ----------------------------------------------------------------- question / check / passage


def _cmd_question(args: argparse.Namespace) -> int:
    from .math import generate_question

    q = generate_question(args.topic, args.seed, _level_number(args.level))
    if args.json:
        print(json.dumps(q.to_dict(), ensure_ascii=False, indent=2))
        return 0
    print(f"[{q.id}]")
    print(q.prompt)
    if q.choices:
        print("   " + "   ".join(f"({chr(65 + i)}) {c}" for i, c in enumerate(q.choices)))
    if args.show_answer:
        print(f"\nAnswer: {q.answer}")
        for s in q.solution:
            print(f"  - {s.text}" + (f"   {s.math}" if s.math else ""))
    else:
        print(f'\nCheck an answer with: taleemsquare check {q.id} "YOUR ANSWER"')
    return 0


def _level_number(level: str) -> int:
    value = _LEVELS.get(str(level).lower())
    if value in (1, 2, 3):
        return int(value)  # type: ignore[arg-type]
    raise CliError("--level must be 1, 2, 3, easy, medium or hard")


def _cmd_check(args: argparse.Namespace) -> int:
    q = question_from_id(args.question_id)
    result = check_answer(q, " ".join(args.answer))
    print(result.feedback)
    return 0 if result.correct else 1


def _cmd_passage(args: argparse.Namespace) -> int:
    if not args.id:
        for p in PASSAGES:
            print(f"  {p.id:<30} {p.genre:<10} US grades {p.grades[0]}-{p.grades[1]:<3} {p.title}")
        return 0
    try:
        p = get_passage(args.id)
    except KeyError as exc:
        raise CliError(str(exc.args[0])) from exc
    print(p.title + "\n")
    print(passage_text(p, args.variant))
    if args.questions:
        print()
        for i, q in enumerate(passage_questions(p, args.variant), 1):
            print(f"{i}. {q.prompt}")
            for k, c in enumerate(q.choices or []):
                print(f"   ({chr(65 + k)}) {c}")
            if args.show_answer:
                print(f"   Answer: {q.answer}")
    print("\nContent from TaleemSquare K-12 Learning Tools, CC BY 4.0")
    return 0


# ------------------------------------------------------------------------------ parser


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=PROG,
        description="Free K-12 math and English learning tools: worksheets, step-by-step calculators, "
        "a curriculum map and homeschool plans. Everything runs on your computer.",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=f"{PROG} {__version__}")
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")

    ws = sub.add_parser("worksheet", help="make a printable worksheet (text, HTML or PDF)",
                        description="Make a worksheet. Without --pdf or --html it prints plain text.",
                        epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    ws.add_argument("--topic", action="append", help="topic ID (repeat, or comma-separate; see: taleemsquare topics --practice)")
    ws.add_argument("--count", type=int, default=20, help="number of questions, 1 to 60 (default 20)")
    ws.add_argument("--level", default="2", help="1/easy, 2/medium, 3/hard or mixed (default medium)")
    ws.add_argument("--seed", help="any number or text; the same seed gives the same sheet")
    ws.add_argument("--from-id", help="reprint a sheet from its worksheet ID")
    ws.add_argument("--pdf", metavar="FILE", help='write a PDF (needs: pip install "taleemsquare[pdf]")')
    ws.add_argument("--html", metavar="FILE", help="write a self-contained HTML file")
    ws.add_argument("--paper", choices=["letter", "a4"], default="letter")
    ws.add_argument("--columns", type=int, choices=[1, 2], help="question columns (default: automatic)")
    ws.add_argument("--solutions", action="store_true", help="add worked solutions")
    ws.add_argument("--no-answer-key", action="store_true", help="leave out the answer key")
    ws.add_argument("--no-name-line", action="store_true", help="leave out the Name/Date line")
    ws.add_argument("--title")
    ws.add_argument("--subtitle")
    ws.add_argument("--footer-text", help="small text at the bottom of each page, e.g. your school")
    ws.add_argument("--footer-url", help="https link printed under the footer text")
    ws.set_defaults(run=_cmd_worksheet)

    so = sub.add_parser("solve", help="step-by-step calculators",
                        description='Show the steps. Example: taleemsquare solve fraction 3/4 + 1/6\n'
                        'Run "taleemsquare solve list" for all 31 calculators.',
                        epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    so.add_argument("calculator", nargs="?", help="calculator name, or list")
    so.add_argument("values", nargs=argparse.REMAINDER, help="the numbers")
    so.add_argument("--json", action="store_true", help="print JSON instead of text")
    so.set_defaults(run=_cmd_solve)

    tp = sub.add_parser("topics", help="list topics for a grade and country",
                        description="Example: taleemsquare topics --grade 5 --country UK",
                        epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    tp.add_argument("--grade", help="grade or year number or code (K, 5, Y5, MYP2 ...)")
    tp.add_argument("--country", help="US (default), UK, Canada, Australia or IB")
    tp.add_argument("--subject", choices=["math", "english"])
    tp.add_argument("--practice", action="store_true", help="list the 73 practice topics instead")
    tp.add_argument("--json", action="store_true")
    tp.set_defaults(run=_cmd_topics)

    pl = sub.add_parser("plan", help="make a homeschool learning plan (CSV and calendar export)",
                        epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    pl.add_argument("--country", default="US")
    pl.add_argument("--grade", required=True)
    pl.add_argument("--subjects", default="math", help="math, english or math,english")
    pl.add_argument("--weeks", type=int, default=12)
    pl.add_argument("--days", type=int, default=4, help="learning days per week")
    pl.add_argument("--minutes", type=int, default=30, help="minutes per subject per day")
    pl.add_argument("--start", help="first Monday, YYYY-MM-DD")
    pl.add_argument("--review-every", type=int, default=6, help="review week every N weeks (0 = never)")
    pl.add_argument("--no-review", action="store_true", help="do not start with last year's topics")
    pl.add_argument("--time", default="16:00", help="calendar start time (default 16:00)")
    pl.add_argument("--csv", metavar="FILE")
    pl.add_argument("--ics", metavar="FILE")
    pl.add_argument("--json", action="store_true")
    pl.set_defaults(run=_cmd_plan)

    qu = sub.add_parser("question", help="generate one practice question",
                        epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    qu.add_argument("--topic", required=True)
    qu.add_argument("--seed", type=int, default=1)
    qu.add_argument("--level", default="2")
    qu.add_argument("--show-answer", action="store_true")
    qu.add_argument("--json", action="store_true")
    qu.set_defaults(run=_cmd_question)

    ck = sub.add_parser("check", help="check an answer to a question ID",
                        description="Exit status 0 when correct, 1 when not.",
                        epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    ck.add_argument("question_id", help="e.g. add-unlike-fractions:2:5")
    ck.add_argument("answer", nargs="+")
    ck.set_defaults(run=_cmd_check)

    pa = sub.add_parser("passage", help="read an original passage with questions (UK or US spelling)",
                        epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    pa.add_argument("id", nargs="?", help="passage ID (omit to list them)")
    pa.add_argument("--variant", choices=["en-US", "en-GB"], default="en-US")
    pa.add_argument("--questions", action="store_true")
    pa.add_argument("--show-answer", action="store_true")
    pa.set_defaults(run=_cmd_passage)
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "run", None):
        parser.print_help()
        return 0
    try:
        return int(args.run(args))
    except (CliError, CalculatorInputError, WorksheetOptionsError, UnknownTopicError, PlanOptionsError, ValueError, KeyError) as exc:
        message = exc.args[0] if isinstance(exc, KeyError) and exc.args else str(exc)
        print(f"{PROG}: {message}", file=sys.stderr)
        return 2
    except ImportError as exc:
        print(f"{PROG}: {exc}", file=sys.stderr)
        return 2
    except BrokenPipeError:  # pragma: no cover
        return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
