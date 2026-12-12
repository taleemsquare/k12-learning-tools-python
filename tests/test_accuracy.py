"""Accuracy: 400+ seeds x 3 levels for every topic, each answer re-derived independently."""

from __future__ import annotations

import re

import pytest

from taleemsquare.math import TOPICS, check_answer, generate_question
from verifiers import VERIFIERS, verify

SEEDS = range(0, 420)
ANSWER_FIXERS = {"integer": "1", "number": "1"}


@pytest.mark.parametrize("topic", [t.id for t in TOPICS])
def test_every_topic_has_an_independent_verifier(topic: str) -> None:
    assert topic in VERIFIERS


@pytest.mark.parametrize("topic", [t.id for t in TOPICS])
def test_answers_are_correct_independent_recheck(topic: str) -> None:
    for difficulty in (1, 2, 3):
        for seed in SEEDS:
            q = generate_question(topic, seed, difficulty)
            verify(q)


@pytest.mark.parametrize("topic", [t.id for t in TOPICS])
def test_generated_questions_are_well_formed(topic: str) -> None:
    for difficulty in (1, 2, 3):
        for seed in SEEDS:
            q = generate_question(topic, seed, difficulty)
            assert q.prompt.strip() and q.answer.strip() and q.solution
            assert q.id == f"{topic}:{difficulty}:{seed}"
            for text in [q.prompt, q.answer, *[t for s in q.solution for t in (s.text, s.math or "")]]:
                assert not re.search(r"NaN|undefined|Infinity|None|\b\d+\.0\b(?!\d)", text), (q.id, text)
            if q.kind == "choice":
                assert q.choices and q.answer in q.choices and len(set(q.choices)) == len(q.choices)
            # deterministic: same inputs, same question
            again = generate_question(topic, seed, difficulty)
            assert again == q


@pytest.mark.parametrize("topic", [t.id for t in TOPICS])
def test_own_answer_is_accepted_and_wrong_answers_rejected(topic: str) -> None:
    for difficulty in (1, 2, 3):
        for seed in range(0, 120):
            q = generate_question(topic, seed, difficulty)
            result = check_answer(q, q.answer)
            assert result.correct, (q.id, q.prompt, q.answer, result.feedback)
            for alt in q.accept or []:
                assert check_answer(q, alt).correct, (q.id, alt)
            assert not check_answer(q, "").correct
            assert not check_answer(q, "banana").correct
            if q.kind in ("integer", "number") and q.tolerance is None:
                assert not check_answer(q, str(int(float(q.answer.replace(",", "").replace("%", "").replace("$", ""))) + 1)).correct
            if q.kind == "choice":
                for c in q.choices or []:
                    assert check_answer(q, c).correct == (c == q.answer)


def _mutate(q):  # type: ignore[no-untyped-def]
    """A deliberately wrong answer of the same kind."""
    from dataclasses import replace

    from independent import num

    if q.kind in ("integer", "number", "fraction"):
        wrong = num(q.answer) + 1
        text = str(wrong.numerator) if wrong.denominator == 1 else f"{wrong.numerator}/{wrong.denominator}"
        return replace(q, answer=text)
    if q.kind == "choice":
        other = next(c for c in q.choices if c != q.answer)
        return replace(q, answer=other)
    if q.kind == "text":
        return replace(q, answer=q.answer + "9")
    if q.kind == "expression":
        return replace(q, answer=q.answer + " + 1")
    if q.kind == "inequality":
        return replace(q, answer=q.answer.replace("<", ">") if "<" in q.answer else q.answer.replace(">", "<"))
    if q.kind == "pair":
        return replace(q, answer="x = 99, y = 99" if q.answer.startswith("x") else "(99, 99)")
    if q.kind == "set":
        return replace(q, answer=q.answer + " or x = 99")
    if q.kind == "time":
        return replace(q, answer="1:01 AM")
    raise AssertionError(q.kind)


@pytest.mark.parametrize("topic", [t.id for t in TOPICS])
def test_verifiers_catch_wrong_answers(topic: str) -> None:
    """The independent verifiers are not vacuous: a wrong answer must fail them."""
    caught = 0
    total = 0
    for difficulty in (1, 2, 3):
        for seed in range(0, 40):
            q = generate_question(topic, seed, difficulty)
            total += 1
            try:
                verify(_mutate(q))
            except Exception:  # noqa: BLE001
                caught += 1
    assert caught == total, f"{topic}: verifier accepted {total - caught} wrong answers"
