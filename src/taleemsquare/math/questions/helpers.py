"""Small helpers used by the topic generators."""

from __future__ import annotations

from fractions import Fraction
from typing import List, Optional

from ..._jsnum import Number, is_integer, js_str
from .._calc_types import Step
from ..fmt import format_int
from ..rational import format_fraction, format_mixed
from .models import QuestionBody


def n(value: Number) -> str:
    """Number for a prompt: thousands separators and a true minus sign (−)."""
    if is_integer(value):
        text = format_int(int(value))
    else:
        text = js_str(value)
    return "\u2212" + text[1:] if text.startswith("-") else text


def a(value: Number) -> str:
    """Number for an answer: plain ASCII so it matches what students type."""
    return format_int(int(value)) if is_integer(value) else js_str(value)


def fr(value: Fraction) -> str:
    """Fraction for a prompt, e.g. ``3/4`` or ``−5/2``."""
    text = format_fraction(value)
    return "\u2212" + text[1:] if text.startswith("-") else text


def pn(value: Number) -> str:
    """Number for a prompt, wrapped in brackets when negative: ``(−3)``."""
    return f"({n(value)})" if value < 0 else n(value)


def mx(value: Fraction) -> str:
    text = format_mixed(value)
    return "\u2212" + text[1:] if text.startswith("-") else text


def step(text: str, math: Optional[str] = None) -> Step:
    return Step(text) if math is None else Step(text, math)


def numeric(
    prompt: str,
    answer: Number,
    solution: List[Step],
    *,
    accept: Optional[List[str]] = None,
    tolerance: Optional[float] = None,
    variable: Optional[str] = None,
    hint: Optional[str] = None,
) -> QuestionBody:
    return QuestionBody(
        prompt=prompt,
        answer=a(answer),
        kind="integer" if is_integer(answer) else "number",
        solution=solution,
        accept=accept,
        tolerance=tolerance,
        variable=variable,
        hint=hint,
    )


def choice(
    prompt: str,
    answer: str,
    choices: List[str],
    solution: List[Step],
    *,
    hint: Optional[str] = None,
) -> QuestionBody:
    if answer not in choices:
        raise ValueError(f"choice answer {answer} missing from {','.join(choices)}")
    if len(set(choices)) != len(choices):
        raise ValueError(f"duplicate choices {','.join(choices)}")
    return QuestionBody(
        prompt=prompt, answer=answer, kind="choice", choices=choices, solution=solution, hint=hint
    )


def compare_symbol(x: Number, y: Number) -> str:
    return "<" if x < y else ">" if x > y else "="
