"""Parity with the TypeScript engine (fixtures made by tools/make_fixtures.mjs with node)."""

from __future__ import annotations

import gzip
import hashlib
import json
import math
import re
from fractions import Fraction
from pathlib import Path
from typing import Any

import pytest

from taleemsquare import math as tm
from taleemsquare.math import (
    CalculatorInputError,
    check_answer,
    format_int,
    format_number,
    generate_question,
    generate_question_set,
    normalize_text,
    parse_clock,
    parse_rational,
    round_to,
)

FIX = Path(__file__).parent / "fixtures"


def _load(name: str) -> Any:
    path = FIX / name
    opener = gzip.open if name.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as fh:  # type: ignore[operator]
        return json.load(fh)


def canon(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


# ------------------------------------------------------------------------ questions

_HASHES = _load("questions-hashes.json.gz")
_FULL = _load("questions-full.json")

# The Python edition adds the place to the prompt when a digit repeats (see CHANGELOG).
_PLACE_CLARIFIER = re.compile(r" in the (?:\w+ )?\w+ place of ")


def _ts_equivalent(q: Any) -> Any:
    """The question as the TypeScript edition would write it (undo the documented fix)."""
    data = q.to_dict()
    if q.topic == "place-value" and _PLACE_CLARIFIER.search(data["prompt"]):
        data["prompt"] = _PLACE_CLARIFIER.sub(" in ", data["prompt"])
    return data


@pytest.mark.parametrize("topic", sorted(_HASHES["hashes"]))
def test_questions_match_typescript_engine(topic: str) -> None:
    """Every topic x 3 levels x 408 seeds gives exactly the same question as the TS engine."""
    mismatches = []
    for difficulty in ("1", "2", "3"):
        for seed, expected in zip(_HASHES["seeds"], _HASHES["hashes"][topic][difficulty]):
            q = generate_question(topic, seed, int(difficulty))
            digest = hashlib.sha1(canon(_ts_equivalent(q)).encode()).hexdigest()[:16]
            if digest != expected:
                mismatches.append((difficulty, seed))
    assert not mismatches, f"{topic}: {len(mismatches)} differ, first {mismatches[:3]}"


def test_full_question_fixtures_match() -> None:
    assert len(_FULL["full"]) > 2000
    for key, ts in _FULL["full"].items():
        topic, difficulty, seed = key.rsplit(":", 2)
        got = _ts_equivalent(generate_question(topic, int(seed), int(difficulty)))
        assert canon(got) == canon(ts), key


def test_topic_list_matches() -> None:
    assert [
        {"id": t.id, "title": t.title, "strand": t.strand, "grades": list(t.grades), "description": t.description}
        for t in tm.TOPICS
    ] == _FULL["topics"]


def test_question_sets_match() -> None:
    for s in _FULL["sets"]:
        qs = generate_question_set(s["topics"], s["count"], s["seed"], s["difficulty"])
        assert [q.id for q in qs] == s["ids"]
        assert [_ts_equivalent(q)["prompt"] for q in qs] == s["prompts"]


def test_rng_matches() -> None:
    for sample in _FULL["rngSample"]:
        r = tm.create_random(sample["seed"])
        assert [r.next() for _ in range(8)] == sample["next"]
        assert [r.int(-5, 20) for _ in range(8)] == sample["ints"]
    for row in _FULL["seedStrings"]:
        assert tm.seed_from_string(row["s"]) == row["seed"]
    for row in _FULL["derived"]:
        assert tm.derive_seed(row["s"], row["i"]) == row["seed"]


# ---------------------------------------------------------------------- calculators

_CASES = _load("calculators.json")


def _norm(v: Any) -> Any:
    if isinstance(v, Fraction):
        return str(v.numerator) if v.denominator == 1 else f"{v.numerator}/{v.denominator}"
    if isinstance(v, dict):
        return {k: _norm(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_norm(x) for x in v]
    return v


def _snake(name: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()


def _call(name: str, args: list) -> Any:  # type: ignore[type-arg]
    fn = getattr(tm, _snake(name))
    if name in ("area", "perimeter", "volume"):
        spec = dict(args[0])
        kind = spec.pop("kind")
        return fn(kind, **spec)
    if name == "solveRightTriangle":
        return fn(args[0], args[1]["side"], args[1]["length"])
    if name == "simplifyRatio":
        return fn(*args)
    if name == "standardDeviation":
        return fn(*args)
    return fn(*args)


def _close(a: Any, b: Any) -> bool:
    if isinstance(a, bool) or isinstance(b, bool):
        return a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9)
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_close(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_close(x, y) for x, y in zip(a, b))
    return a == b


# combinations/permutations: the TS engine uses floating point and loses exactness for large inputs
_EXACT_ONLY = {("combinations", 52, 5), ("combinations", 30, 15), ("combinations", 40, 20)}


@pytest.mark.parametrize("index", range(len(_CASES)))
def test_calculators_match_typescript_engine(index: int) -> None:
    case = _CASES[index]
    name, args, expect = case["name"], case["args"], case["expect"]
    if name in ("combinations", "permutations") and "error" not in expect:
        n = args[0]
        if (name == "combinations" and n > 40) or (name == "permutations" and n > 15):
            pytest.skip("TypeScript uses floating point here; the Python edition is exact (see test_exact_counting)")
    if "error" in expect:
        with pytest.raises(CalculatorInputError) as info:
            _call(name, args)
        assert str(info.value) == expect["error"]
        return
    got = _call(name, args)
    assert got.result == expect["result"], (name, args)
    assert [s.to_dict() for s in got.steps] == expect["steps"], (name, args)
    assert _close(_norm(got.value), expect["value"]), (name, args, got.value, expect["value"])


def test_calculator_count() -> None:
    assert len(tm.CALCULATORS) == 31
    assert len(_CASES) >= 350
    names = {c["name"] for c in _CASES}
    assert {_snake(n) for n in names} == set(tm.CALCULATORS)


def test_exact_counting() -> None:
    assert tm.combinations(52, 5).value == 2598960
    assert tm.combinations(60, 30).value == math.comb(60, 30)
    assert tm.permutations(20, 20).value == math.factorial(20)
    assert tm.permutations(20, 20).result == "2,432,902,008,176,640,000"


# ----------------------------------------------------------------- answer checking


_CHECKS = _load("checks.json.gz")


def test_answer_checking_matches_typescript_engine() -> None:
    assert len(_CHECKS) > 40000
    bad = []
    from taleemsquare.math import question_from_id

    cache: dict = {}
    for qid, text, correct, almost, feedback in _CHECKS:
        q = cache.get(qid) or cache.setdefault(qid, question_from_id(qid))
        r = check_answer(q, text)
        got = (r.correct, r.almost, r.feedback)
        # compare only on questions that are identical to the TS ones (see place-value note)
        if got != (correct, almost, feedback):
            bad.append((qid, text, got, (correct, almost, feedback)))
    assert not bad, f"{len(bad)} differences, first: {bad[:3]}"


_MISC = _load("misc.json")


def test_text_and_number_helpers_match() -> None:
    for s, expected in _MISC["normalizeText"]:
        assert normalize_text(s) == expected
    for s, expected in _MISC["parseClock"]:
        assert parse_clock(s) == expected
    for s, expected in _MISC["parseRational"]:
        got = parse_rational(s)
        assert (None if got is None else _norm(got)) == expected, s
    for value, places, expected in _MISC["formatNumber"]:
        assert format_number(value, places) == expected, (value, places)
    for value, expected in _MISC["formatInt"]:
        assert format_int(value) == expected
    for value, places, expected in _MISC["roundTo"]:
        assert round_to(value, places) == expected, (value, places)


def test_expression_helpers_match() -> None:
    for a, b, expected in _MISC["expressions"]:
        assert tm.expressions_equal(a, b) is expected, (a, b)
    for text, expected in _MISC["arithmetic"]:
        got = tm.evaluate_arithmetic(text)
        assert got == expected or (got is not None and expected is not None and math.isclose(got, expected)), text
