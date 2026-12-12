"""Curriculum map, planner and English helpers: parity with the TypeScript packages."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import Any

import pytest

from taleemsquare import curriculum as cur
from taleemsquare import english as eng
from taleemsquare.math import check_answer, has_topic

FX = json.loads((Path(__file__).parent / "fixtures" / "curriculum-english.json").read_text(encoding="utf-8"))


def test_dataset_shape() -> None:
    assert len(cur.TOPIC_MAP) == 82
    assert set(cur.SYSTEMS) == {"us", "england", "canada", "australia", "ib"}
    assert len({t.id for t in cur.TOPIC_MAP}) == 82
    assert len(cur.SOURCES) == 12
    for t in cur.TOPIC_MAP:
        for p in t.prerequisites:
            assert cur.get_curriculum_topic(p)
        assert set(t.placements) == set(cur.SYSTEMS)
    # every math topic in the curriculum has a practice generator
    math_topics = [t for t in cur.TOPIC_MAP if t.subject == "math"]
    assert len(math_topics) == 73 and all(has_topic(t.id) for t in math_topics)
    assert all(t.has_practice for t in math_topics)
    assert not any(t.has_practice for t in cur.TOPIC_MAP if t.subject == "english")


def test_placements_match() -> None:
    for tid, system, ts in FX["placeTopic"]:
        got = cur.place_topic(tid, system)
        assert (got.from_grade, got.to_grade, got.strand, got.method) == (ts["from"], ts["to"], ts["strand"], ts["method"])


def test_topics_for_grade_level_match() -> None:
    for system, code, subject, ids in FX["forGrade"]:
        assert [t.id for t in cur.topics_for_grade_level(system, code, subject)] == ids


def test_grade_conversion_matches() -> None:
    for frm, code, to, expected in FX["convert"]:
        got = cur.convert_grade(frm, code, to)
        assert (got.code if got else None) == expected


def test_prerequisites_match() -> None:
    for tid, chain, nxt in FX["chain"]:
        assert cur.prerequisite_chain(tid) == chain
        assert [t.id for t in cur.next_topics(tid)] == nxt
    for ids, ordered in FX["order"]:
        assert cur.order_topics(ids) == ordered


def test_no_prerequisite_cycles() -> None:
    assert len(cur.order_topics([t.id for t in cur.TOPIC_MAP])) == 82


_PLAN_ARGS = {
    "daysPerWeek": "days_per_week",
    "minutesPerSession": "minutes_per_session",
    "startDate": "start_date",
    "reviewEvery": "review_every",
    "includeReview": "include_review",
}


@pytest.mark.parametrize("index", range(len(FX["plans"])))
def test_learning_plans_match(index: int) -> None:
    case = FX["plans"][index]
    kwargs = {_PLAN_ARGS.get(k, k): v for k, v in case["options"].items()}
    plan = cur.create_learning_plan(**kwargs)
    ts = case["plan"]
    assert plan.title == ts["title"] and plan.grade == ts["grade"] and plan.grade_label == ts["gradeLabel"]
    assert plan.disclaimer == ts["disclaimer"]
    assert len(plan.weeks) == len(ts["weeks"])
    for w, tw in zip(plan.weeks, ts["weeks"]):
        assert (w.week, w.start_date, w.focus) == (tw["week"], tw.get("startDate"), tw["focus"])
        assert [
            (s.day, s.date, s.subject, s.topic_id, s.topic_title, s.minutes, s.activity) for s in w.sessions
        ] == [
            (s["day"], s.get("date"), s["subject"], s["topicId"], s["topicTitle"], s["minutes"], s["activity"])
            for s in tw["sessions"]
        ]
    assert plan.to_csv() == case["csv"]
    if case["ics"]:
        assert plan.to_ics() == case["ics"]
    else:
        with pytest.raises(cur.PlanOptionsError):
            plan.to_ics()


def test_plan_csv_parses_and_neutralises_formulas() -> None:
    plan = cur.create_learning_plan("us", "G3", ["math", "english"], 4, 3, 30, start_date="2027-01-04")
    rows = list(csv.reader(io.StringIO(plan.to_csv())))
    assert rows[0] == ["Week", "Day", "Date", "Subject", "Topic", "Activity", "Minutes"]
    assert len(rows) > 10
    assert plan.to_csv() == cur.plan_to_csv(plan)
    assert cur.plan_to_csv.__doc__ and "=" not in "".join(r[4][:1] for r in rows[1:])


def test_plan_options_are_validated() -> None:
    for kwargs in (
        dict(system="mars", grade="G4", subjects=["math"], weeks=4, days_per_week=3, minutes_per_session=30),
        dict(system="us", grade="G99", subjects=["math"], weeks=4, days_per_week=3, minutes_per_session=30),
        dict(system="us", grade="G4", subjects=[], weeks=4, days_per_week=3, minutes_per_session=30),
        dict(system="us", grade="G4", subjects=["art"], weeks=4, days_per_week=3, minutes_per_session=30),
        dict(system="us", grade="G4", subjects=["math"], weeks=0, days_per_week=3, minutes_per_session=30),
        dict(system="us", grade="G4", subjects=["math"], weeks=4, days_per_week=8, minutes_per_session=30),
        dict(system="us", grade="G4", subjects=["math"], weeks=4, days_per_week=3, minutes_per_session=5),
        dict(system="us", grade="G4", subjects=["math"], weeks=4, days_per_week=3, minutes_per_session=30, start_date="2027-13-45"),
        dict(system="us", grade="G4", subjects=["math"], weeks=4, days_per_week=3, minutes_per_session=30, start_date="Jan 4"),
    ):
        with pytest.raises(cur.PlanOptionsError):
            cur.create_learning_plan(**kwargs)  # type: ignore[arg-type]


def test_friendly_names_and_grades() -> None:
    assert cur.resolve_system("UK") == "england"
    assert cur.resolve_system("Australia") == "australia"
    assert cur.find_grade("england", "5").code == "Y5"  # type: ignore[union-attr]
    assert cur.find_grade("us", "5").code == "G5"  # type: ignore[union-attr]
    assert cur.find_grade("us", "K").code == "K"  # type: ignore[union-attr]
    assert cur.find_grade("ib", "MYP2").code == "MYP2"  # type: ignore[union-attr]
    assert cur.find_grade("us", "99") is None
    assert cur.grade_for_us_grade("england", 5).code == "Y6"  # type: ignore[union-attr]
    with pytest.raises(ValueError):
        cur.resolve_system("narnia")


# ------------------------------------------------------------------------ English


def test_passages_and_attribution() -> None:
    assert len(eng.PASSAGES) == 12
    assert "CC BY 4.0" in eng.ATTRIBUTION and "TaleemSquare" in eng.ATTRIBUTION
    for p in eng.PASSAGES:
        assert len(p.questions) >= 3
        for q in p.questions:
            assert 0 <= q.answer < 4 and len(set(q.choices)) == 4


def test_spelling_helpers_match() -> None:
    e = FX["english"]
    for text, variant, expected in e["localize"]:
        assert eng.localize_spelling(text, variant) == expected, (text, variant)
    for word, variant, expected in e["accepted"]:
        assert eng.is_accepted_spelling(word, variant) is expected, (word, variant)
    with pytest.raises(ValueError):
        eng.localize_spelling("x", "fr-FR")


def test_passage_text_and_questions_match() -> None:
    e: Any = FX["english"]
    for pid, variant, expected in e["passageText"]:
        assert eng.passage_text(eng.get_passage(pid), variant) == expected
    for pid, variant, expected in e["passageQuestions"]:
        qs = eng.passage_questions(eng.get_passage(pid), variant)
        got = [
            {"id": q.id, "prompt": q.prompt, "answer": q.answer, "choices": q.choices, "explanation": q.solution[0].text}
            for q in qs
        ]
        assert got == expected
        for q in qs:
            assert check_answer(q, q.answer).correct
            assert not check_answer(q, next(c for c in (q.choices or []) if c != q.answer)).correct
    for pid, count in e["wordCount"]:
        assert eng.word_count(eng.get_passage(pid).text) == count


def test_passages_for_grade() -> None:
    assert {p.id for p in eng.passages_for_grade(0)} <= {p.id for p in eng.PASSAGES}
    assert all(p.grades[0] <= 5 <= p.grades[1] for p in eng.passages_for_grade(5))
