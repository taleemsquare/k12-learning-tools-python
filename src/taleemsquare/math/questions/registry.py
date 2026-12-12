"""The topic registry and the deterministic question generator."""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Sequence, Union

from ..._jsnum import to_uint32
from ..._rng import create_random, derive_seed, seed_from_string
from .models import Question, Topic
from .t_advanced import TOPICS as _ADVANCED
from .t_algebra import TOPICS as _ALGEBRA
from .t_decimals import TOPICS as _DECIMALS
from .t_fractions import TOPICS as _FRACTIONS
from .t_geometry import TOPICS as _GEOMETRY
from .t_whole import TOPICS as _WHOLE

__all__ = [
    "TOPICS",
    "UnknownTopicError",
    "generate_question",
    "generate_question_set",
    "get_topic",
    "has_topic",
    "question_from_id",
    "topics_for_grade",
]

#: Every topic, ordered roughly from Kindergarten to Grade 12.
TOPICS: List[Topic] = sorted(
    [*_WHOLE, *_FRACTIONS, *_DECIMALS, *_GEOMETRY, *_ALGEBRA, *_ADVANCED],
    key=lambda t: (t.grades[0], t.grades[1]),
)

_BY_ID: Dict[str, Topic] = {t.id: t for t in TOPICS}


class UnknownTopicError(KeyError, ValueError):
    """The topic ID (or question ID) does not exist."""

    def __str__(self) -> str:
        return str(self.args[0]) if self.args else ""


def get_topic(topic_id: str) -> Topic:
    topic = _BY_ID.get(topic_id)
    if topic is None:
        raise UnknownTopicError(f'Unknown topic "{topic_id}". See TOPICS for the list.')
    return topic


def has_topic(topic_id: str) -> bool:
    return topic_id in _BY_ID


def topics_for_grade(
    grade: int, include_review: bool = False, strand: Optional[str] = None
) -> List[Topic]:
    """Topics taught in a US grade (K = 0), optionally with a review band of earlier grades."""
    out = []
    for t in TOPICS:
        in_band = t.grades[0] <= grade <= t.grades[1]
        review = include_review and t.grades[1] == grade - 1
        if (in_band or review) and (not strand or t.strand == strand):
            out.append(t)
    return out


def generate_question(topic_id: str, seed: int, difficulty: int = 2) -> Question:
    """Generates one question. The same topic, difficulty and seed always give the same question.

    >>> q = generate_question("add-unlike-fractions", seed=5, difficulty=2)
    >>> q.prompt
    '5/7 + 2/3 = ?'
    >>> q.answer
    '1 8/21'
    """
    topic = get_topic(topic_id)
    if difficulty not in (1, 2, 3):
        raise ValueError("difficulty must be 1, 2 or 3")
    seed = to_uint32(seed)
    body = topic.generate(create_random(seed), difficulty)
    return Question(
        prompt=body.prompt,
        answer=body.answer,
        kind=body.kind,
        solution=body.solution,
        choices=body.choices,
        accept=body.accept,
        tolerance=body.tolerance,
        form=body.form,
        variable=body.variable,
        hint=body.hint,
        id=f"{topic.id}:{difficulty}:{seed}",
        topic=topic.id,
        difficulty=difficulty,
        seed=seed,
    )


def question_from_id(question_id: str) -> Question:
    """Recreates a question from its ID (``topic:difficulty:seed``)."""
    m = re.match(r"^([a-z0-9-]+):([123]):([0-9]+)$", question_id)
    if not m:
        raise UnknownTopicError(f'Invalid question id "{question_id}"')
    return generate_question(m.group(1), seed=int(m.group(3)), difficulty=int(m.group(2)))


def generate_question_set(
    topics: Sequence[str],
    count: int,
    seed: Union[int, str] = 0,
    difficulty: Union[int, str, None] = None,
) -> List[Question]:
    """Generates ``count`` questions spread evenly over the topics, avoiding repeated prompts.

    ``difficulty`` is 1, 2 or 3, or ``"mixed"`` to climb from easy to hard across the set
    (default 2). Deterministic for a given seed.
    """
    if len(topics) == 0:
        raise UnknownTopicError("Choose at least one topic")
    if isinstance(count, bool) or not isinstance(count, int) or count < 1 or count > 200:
        raise ValueError("count must be between 1 and 200")
    for t in topics:
        get_topic(t)
    base = seed_from_string(seed) if isinstance(seed, str) else to_uint32(seed)
    seen = set()
    out: List[Question] = []
    for i in range(count):
        topic = topics[i % len(topics)]
        if difficulty == "mixed":
            diff = 1 + (i * 3) // count
        elif difficulty is None:
            diff = 2
        else:
            diff = int(difficulty)
        q = generate_question(topic, seed=derive_seed(base, i), difficulty=diff)
        attempt = 1
        while q.prompt in seen and attempt < 25:
            q = generate_question(topic, seed=derive_seed(base, i + attempt * 1000), difficulty=diff)
            attempt += 1
        seen.add(q.prompt)
        out.append(q)
    return out
