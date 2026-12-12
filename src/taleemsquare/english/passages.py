"""Twelve original reading passages with comprehension questions (CC BY 4.0).

Grade bands are a guide to typical difficulty (US grades, K = 0), not a measured
readability level. Teachers should judge fit for their own learners.
Content from TaleemSquare K-12 Learning Tools
(https://github.com/taleemsquare/k12-learning-tools), CC BY 4.0.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Tuple

from .._data import load_json
from ..math._calc_types import Step
from ..math.questions.models import Question
from .localize import localize_spelling


@dataclass(frozen=True)
class PassageQuestion:
    #: literal, inference, vocabulary, main-idea, sequence or author-purpose
    skill: str
    prompt: str
    choices: Tuple[str, str, str, str]
    #: Index into ``choices``.
    answer: int
    explanation: str

    @property
    def answer_text(self) -> str:
        return self.choices[self.answer]


@dataclass(frozen=True)
class Passage:
    id: str
    title: str
    #: ``fiction`` or ``nonfiction``
    genre: str
    grades: Tuple[int, int]
    text: str
    questions: Tuple[PassageQuestion, ...]


def _build() -> List[Passage]:
    out = []
    for p in load_json("passages.json")["passages"]:
        qs = tuple(
            PassageQuestion(
                skill=q["skill"],
                prompt=q["prompt"],
                choices=(q["choices"][0], q["choices"][1], q["choices"][2], q["choices"][3]),
                answer=q["answer"],
                explanation=q["explanation"],
            )
            for q in p["questions"]
        )
        out.append(Passage(p["id"], p["title"], p["genre"], (p["grades"][0], p["grades"][1]), p["text"], qs))
    return out


PASSAGES: List[Passage] = _build()


def get_passage(passage_id: str) -> Passage:
    for p in PASSAGES:
        if p.id == passage_id:
            return p
    raise KeyError(f'Unknown passage "{passage_id}"')


def passages_for_grade(grade: int) -> List[Passage]:
    """Passages whose grade band includes a US grade (K = 0)."""
    return [p for p in PASSAGES if p.grades[0] <= grade <= p.grades[1]]


def word_count(text: str) -> int:
    return len([w for w in re.split(r"\s+", text) if w and re.search(r"[A-Za-z0-9]", w)])


def passage_text(passage: Passage, variant: str = "en-US") -> str:
    """The passage text in American (``en-US``) or British (``en-GB``) spelling."""
    return localize_spelling(passage.text, variant)


def passage_questions(passage: Passage, variant: str = "en-US") -> List[Question]:
    """Turns a passage into checkable multiple-choice questions (choices in their original order)."""

    def loc(s: str) -> str:
        return localize_spelling(s, variant)

    return [
        Question(
            id=f"passage:{passage.id}:{i}",
            topic=f"reading:{pq.skill}",
            difficulty=2,
            seed=i,
            prompt=loc(pq.prompt),
            answer=loc(pq.choices[pq.answer]),
            kind="choice",
            choices=[loc(c) for c in pq.choices],
            solution=[Step(loc(pq.explanation))],
        )
        for i, pq in enumerate(passage.questions)
    ]
