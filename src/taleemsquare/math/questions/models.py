"""Data types for generated questions and topics."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

from ..._rng import Random
from .._calc_types import Step

#: 1 = easy, 2 = medium, 3 = hard (relative to the topic's own grade band).
Difficulty = int

STRANDS = (
    "counting-and-place-value",
    "addition-and-subtraction",
    "multiplication-and-division",
    "fractions",
    "decimals-and-percentages",
    "ratio-and-proportion",
    "number-theory",
    "algebra",
    "functions-and-sequences",
    "geometry",
    "measurement",
    "statistics-and-probability",
    "trigonometry",
    "calculus",
)

#: How an answer is checked (see :func:`taleemsquare.math.check_answer`).
ANSWER_KINDS = (
    "integer",
    "number",
    "fraction",
    "choice",
    "text",
    "expression",
    "inequality",
    "pair",
    "set",
    "time",
)


@dataclass
class QuestionBody:
    """A question without its identity: prompt, expected answer and worked solution."""

    prompt: str
    answer: str
    kind: str
    solution: List[Step] = field(default_factory=list)
    choices: Optional[List[str]] = None
    accept: Optional[List[str]] = None
    tolerance: Optional[float] = None
    form: Optional[str] = None
    #: Variable used by expression and inequality answers (default "x").
    variable: Optional[str] = None
    hint: Optional[str] = None


@dataclass
class Question(QuestionBody):
    """A generated question. The same ``id`` always regenerates the same question."""

    #: Stable ID: ``topic:difficulty:seed``.
    id: str = ""
    topic: str = ""
    difficulty: int = 2
    seed: int = 0

    def to_dict(self) -> Dict[str, Any]:
        """JSON-friendly dict (keys with no value are left out)."""
        out: Dict[str, Any] = {
            "id": self.id,
            "topic": self.topic,
            "difficulty": self.difficulty,
            "seed": self.seed,
            "prompt": self.prompt,
            "answer": self.answer,
            "kind": self.kind,
            "solution": [s.to_dict() for s in self.solution],
        }
        for key in ("choices", "accept", "tolerance", "form", "variable", "hint"):
            value = getattr(self, key)
            if value is not None:
                out[key] = value
        return out


@dataclass
class Topic:
    """One practice topic."""

    id: str
    title: str
    strand: str
    #: Typical US grade band where the skill is taught (K = 0).
    grades: Tuple[int, int]
    description: str
    generate: Callable[[Random, int], QuestionBody]

    def __repr__(self) -> str:
        return f"Topic({self.id!r}, grades={self.grades})"
