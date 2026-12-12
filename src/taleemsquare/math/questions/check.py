"""Answer checking.

:func:`check_answer` compares what a learner typed with a question's expected
answer, accepting equivalent forms (``0.5``, ``1/2``, ``50%``) and giving a short
hint when the value is right but the form is not (for example an unsimplified
fraction).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import List, Optional, Tuple

from ..._jsnum import js_round
from ..expression import compile_expression, expressions_equal, normalize_expression
from ..rational import gcd, parse_rational, to_number
from .models import QuestionBody

__all__ = ["CheckResult", "check_answer", "normalize_text", "parse_clock"]


@dataclass
class CheckResult:
    """The outcome of checking one answer."""

    correct: bool
    feedback: str
    #: The value is right but not in the form asked for. Counts as not correct.
    almost: bool = False

    def __bool__(self) -> bool:
        return self.correct


_CORRECT = CheckResult(True, "Correct!")


def _wrong(feedback: str = "Not quite. Check your working and try again.") -> CheckResult:
    return CheckResult(False, feedback)


def normalize_text(text: str) -> str:
    """Lowercase, unify minus signs and dashes, collapse spaces."""
    out = unicodedata.normalize("NFKC", text.lower())
    out = re.sub("[\u2212\u2013\u2014]", "-", out)
    out = re.sub("[\u2019\u2018]", "'", out)
    out = re.sub(r'[.,!?;:"]+$', "", out)
    out = re.sub(r"\s+", " ", out)
    return out.strip()


def _compact(text: str) -> str:
    return re.sub(r"\s+", "", normalize_text(text))


def _strip_label(text: str, variable: Optional[str] = None) -> str:
    out = text.strip()
    out = re.sub("[\u2212\u2013]", "-", out)
    v = re.escape(variable) if variable else "[a-z]"
    out = re.sub(rf"^\s*{v}\s*=\s*", "", out, flags=re.I)
    out = re.sub(r"^\$", "", out)
    out = re.sub(
        "\\s*(%|\u00b0|degrees?|[a-z]{1,3}\u00b2?|[a-z]{1,3}\u00b3?|units?)\\s*$", "", out, flags=re.I
    )
    return out.strip()


def _parse_number(text: str, variable: Optional[str] = None):  # type: ignore[no-untyped-def]
    return parse_rational(_strip_label(text, variable))


def _in_form(value: str, form: Optional[str]) -> Tuple[bool, Optional[str]]:
    text = value.strip()
    if not form or form in ("any", "factored"):
        return True, None
    mixed = re.match(r"^-?[0-9]+\s+[0-9]+\s*/\s*[0-9]+$", text) is not None
    fraction = re.match(r"^-?[0-9]+\s*/\s*[0-9]+$", text)
    if form == "mixed":
        if re.match(r"^-?[0-9]+$", text):
            return True, None
        if not mixed:
            return False, "Right value, but write it as a mixed number (for example 2 3/4)."
        m = re.search(r"([0-9]+)\s*/\s*([0-9]+)$", text)
        if m and (int(m.group(1)) >= int(m.group(2)) or gcd(int(m.group(1)), int(m.group(2))) != 1):
            return False, "Right value, but the fraction part should be proper and simplified."
        return True, None
    if form == "improper":
        if mixed:
            return False, "Right value, but write it as an improper fraction (for example 11/4)."
        return True, None
    # simplest
    if fraction:
        top, bottom = fraction.group(0).split("/")
        if gcd(int(top), int(bottom)) != 1:
            return False, "Right value, but simplify the fraction fully."
        if re.search(r"/\s*1$", text):
            return False, "Right value, but write it as a whole number."
    m = re.search(r"([0-9]+)\s*/\s*([0-9]+)$", text) if mixed else None
    if m and gcd(int(m.group(1)), int(m.group(2))) != 1:
        return False, "Right value, but simplify the fraction fully."
    return True, None


def _check_numeric(q: QuestionBody, text: str) -> CheckResult:
    expected = _parse_number(q.answer, q.variable)
    given = _parse_number(text, q.variable)
    if given is None:
        return _wrong("Enter a number, for example 12, 3/4 or 0.5.")
    if expected is None:
        return _wrong()
    if q.tolerance is not None:
        ok = abs(to_number(given) - to_number(expected)) <= q.tolerance + 1e-12
        return _CORRECT if ok else _wrong()
    if given != expected:
        return _wrong()
    ok, message = _in_form(_strip_label(text, q.variable), q.form)
    if not ok:
        return CheckResult(False, message or "Right value, wrong form.", almost=True)
    return _CORRECT


def _parse_number_list(text: str) -> Optional[List[float]]:
    cleaned = re.sub("[\u2212\u2013]", "-", text)
    cleaned = re.sub(r"[(){}\[\]]", " ", cleaned)
    parts = [p.strip() for p in re.split(r"\s*(?:,|;|\bor\b|\band\b)\s*", cleaned, flags=re.I)]
    values: List[float] = []
    for p in parts:
        if not p:
            continue
        r = parse_rational(re.sub(r"^[a-z]\s*=\s*", "", p, flags=re.I))
        if r is None:
            return None
        values.append(to_number(r))
    return values


def _same_numbers(a: List[float], b: List[float], ordered: bool, tol: float = 1e-9) -> bool:
    if len(a) != len(b):
        return False
    x = a if ordered else sorted(a)
    y = b if ordered else sorted(b)
    return all(abs(v - y[i]) <= tol for i, v in enumerate(x))


def _parse_pair(text: str) -> Optional[Tuple[float, float]]:
    cleaned = re.sub("[\u2212\u2013]", "-", text)
    named = re.search(r"x\s*=\s*([^,;]+)[,;\s]+(?:and\s+)?y\s*=\s*(.+)", cleaned, flags=re.I)
    if named:
        parts = [named.group(1), named.group(2)]
    else:
        parts = re.split(r"\s*[,;]\s*", re.sub(r"[()]", "", cleaned))
    if len(parts) != 2:
        return None
    x = parse_rational(parts[0].strip())
    y = parse_rational(parts[1].strip())
    return (to_number(x), to_number(y)) if x is not None and y is not None else None


_FLIP = {"<": ">", ">": "<", "<=": ">=", ">=": "<="}


def _parse_inequality(text: str, variable: str) -> Optional[Tuple[str, float]]:
    t = re.sub("[\u2212\u2013]", "-", text)
    t = t.replace("\u2264", "<=").replace("\u2265", ">=")
    t = re.sub(r"\s+", "", t)
    v = re.escape(variable.lower())
    m = re.match(rf"^{v}(<=|>=|<|>)(.+)$", t, flags=re.I)
    if m:
        r = parse_rational(m.group(2))
        return (m.group(1), to_number(r)) if r is not None else None
    m = re.match(rf"^(.+?)(<=|>=|<|>){v}$", t, flags=re.I)
    if m:
        r = parse_rational(m.group(1))
        return (_FLIP[m.group(2)], to_number(r)) if r is not None else None
    return None


def parse_clock(text: str) -> Optional[int]:
    """Minutes after midnight for ``4:15 PM``, ``4:15pm``, ``16:15`` or ``4:15 p.m.``."""
    t = re.sub(r"\s+", "", text.lower().replace(".", ""))
    m = re.match(r"^([0-9]{1,2}):([0-9]{2})(am|pm)?$", t)
    if not m:
        return None
    h = int(m.group(1))
    minute = int(m.group(2))
    if minute > 59 or h > 23:
        return None
    if m.group(3):
        if h < 1 or h > 12:
            return None
        if m.group(3) == "am":
            h = 0 if h == 12 else h
        else:
            h = 12 if h == 12 else h + 12
    return h * 60 + minute


def _is_factored_form(text: str) -> bool:
    t = normalize_expression(text)
    return (
        re.match(r"^-?[0-9]*[a-z]?(\([^()]+\))+(\^[0-9])?$", t, flags=re.I) is not None
        and t.count("(") >= 1
        and re.search(r"\)[+-]", t) is None
    )


def _norm_case(x: str) -> str:
    out = unicodedata.normalize("NFKC", x)
    out = re.sub("[\u2212\u2013\u2014]", "-", out)
    out = re.sub("[\u2019\u2018]", "'", out)
    out = re.sub("[\u201c\u201d]", '"', out)
    return re.sub(r"\s+", " ", out).strip()


def check_answer(q: QuestionBody, text: str) -> CheckResult:
    """Checks a typed answer against a question. Never raises.

    >>> from taleemsquare.math import generate_question, check_answer
    >>> q = generate_question("add-unlike-fractions", seed=5)
    >>> check_answer(q, q.answer).correct
    True
    """
    if not text or not text.strip():
        return _wrong("Type an answer first.")
    try:
        kind = q.kind
        if kind in ("integer", "number", "fraction"):
            return _check_numeric(q, text)
        if kind == "choice":
            # Keep punctuation: some choices differ only by it ("Where is it?" vs "Where is it.").
            lowered = _norm_case(text).lower()
            choices = q.choices or []
            exact = next((c for c in choices if _norm_case(c) == _norm_case(text)), None)
            loose = [c for c in choices if _norm_case(c).lower() == lowered]
            picked: Optional[str]
            if exact is not None:
                picked = exact
            elif len(loose) == 1:
                picked = loose[0]
            elif re.match(r"^[a-z]$", lowered) and len(loose) == 0:
                idx = ord(lowered) - 97
                picked = choices[idx] if 0 <= idx < len(choices) else None
            else:
                picked = None
            if picked is not None and _norm_case(picked) == _norm_case(q.answer):
                return _CORRECT
            return _wrong()
        if kind == "text":
            given = _compact(text)
            ok = any(_compact(a) == given for a in [q.answer, *(q.accept or [])])
            return _CORRECT if ok else _wrong()
        if kind == "expression":
            variable = q.variable or "x"
            given = re.sub(r"^\s*[a-z]\s*'?\s*(\([a-z]\))?\s*=\s*", "", text, flags=re.I)
            if compile_expression(given, variable) is None:
                return _wrong("That expression could not be read. Use ^ for powers, e.g. x^2 + 3x.")
            if not expressions_equal(given, q.answer, variable):
                return _wrong()
            if q.form == "factored" and not _is_factored_form(given):
                return CheckResult(
                    False,
                    "Equivalent, but write it in factored form, e.g. (x + 2)(x \u2212 3).",
                    almost=True,
                )
            return _CORRECT
        if kind == "inequality":
            variable = q.variable or "x"
            expected_ineq = _parse_inequality(q.answer, variable)
            got = _parse_inequality(text, variable)
            if got is None:
                return _wrong(f"Write the answer like {variable} < 4 or {variable} \u2265 -2.")
            ok = (
                expected_ineq is not None
                and expected_ineq[0] == got[0]
                and abs(expected_ineq[1] - got[1]) < 1e-9
            )
            return _CORRECT if ok else _wrong()
        if kind == "pair":
            ep = _parse_pair(q.answer)
            gp = _parse_pair(text)
            if gp is None:
                return _wrong("Write the answer like x = 2, y = -1 or (2, -1).")
            ok = ep is not None and _same_numbers(list(ep), list(gp), True)
            return _CORRECT if ok else _wrong()
        if kind == "set":
            ea = _parse_number_list(q.answer)
            ga = _parse_number_list(text)
            if ga is None:
                return _wrong("List the values separated by commas or 'or'.")

            def uniq(xs: List[float]) -> List[float]:
                seen: List[float] = []
                for v in xs:
                    r = js_round(v * 1e9) / 1e9
                    if r not in seen:
                        seen.append(r)
                return seen

            tol = q.tolerance if q.tolerance is not None else 1e-9
            ok = ea is not None and _same_numbers(uniq(ea), uniq(ga), False, tol)
            return _CORRECT if ok else _wrong()
        if kind == "time":
            et = parse_clock(q.answer)
            gt = parse_clock(text)
            if gt is None:
                return _wrong("Write a time like 4:15 PM.")
            return _CORRECT if et == gt else _wrong()
    except Exception:  # noqa: BLE001 - checking must never raise
        return _wrong()
    return _wrong()
