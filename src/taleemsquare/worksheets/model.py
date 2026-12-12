"""Worksheet model: build a worksheet from topics, and recreate it from its ID."""

from __future__ import annotations

import re
import secrets
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Dict, List, Optional, Sequence, Union

from .._jsnum import to_uint32
from .._rng import seed_from_string
from ..math.questions import Question, generate_question_set, get_topic

if TYPE_CHECKING:
    pass

Difficulty = Union[int, str]

_DIFF_CODE: Dict[str, str] = {"1": "e", "2": "m", "3": "h", "mixed": "x"}
_CODE_DIFF: Dict[str, Difficulty] = {"e": 1, "m": 2, "h": 3, "x": "mixed"}
_DIFF_LABEL: Dict[str, str] = {"1": "Easy", "2": "Medium", "3": "Hard", "mixed": "Mixed (easy to hard)"}
_BASE36 = "0123456789abcdefghijklmnopqrstuvwxyz"


class WorksheetOptionsError(ValueError):
    """The worksheet options are not valid."""


def _to_base36(value: int) -> str:
    if value == 0:
        return "0"
    out = ""
    while value:
        value, rem = divmod(value, 36)
        out = _BASE36[rem] + out
    return out


@dataclass
class Worksheet:
    """A printable worksheet. ``id`` recreates this exact sheet (see :func:`worksheet_from_id`)."""

    id: str
    title: str
    subtitle: str
    topics: List[str]
    difficulty: Difficulty
    seed: int
    questions: List[Question] = field(default_factory=list)

    def to_html(self, **options: object) -> str:
        """Self-contained printable HTML. See :class:`taleemsquare.worksheets.RenderOptions`."""
        from .html import render_worksheet_html

        return render_worksheet_html(self, **options)  # type: ignore[arg-type]

    def to_pdf(self, **options: object) -> bytes:
        """PDF bytes. Needs the ``pdf`` extra: ``pip install "taleemsquare[pdf]"``."""
        from .pdf import render_worksheet_pdf

        return render_worksheet_pdf(self, **options)  # type: ignore[arg-type]

    def save_html(self, path: Union[str, Path], **options: object) -> Path:
        target = Path(path)
        target.write_text(self.to_html(**options), encoding="utf-8")
        return target

    def save_pdf(self, path: Union[str, Path], **options: object) -> Path:
        target = Path(path)
        target.write_bytes(self.to_pdf(**options))
        return target


def encode_worksheet_id(topics: Sequence[str], difficulty: Difficulty, count: int, seed: int) -> str:
    """The short code that recreates a worksheet: ``topic.topic_<level><count>_<seed in base 36>``."""
    return f"{'.'.join(topics)}_{_DIFF_CODE[str(difficulty)]}{count}_{_to_base36(to_uint32(seed))}"


def create_worksheet(
    topics: Sequence[str],
    count: int,
    seed: Union[int, str, None] = None,
    difficulty: Difficulty = 2,
    title: Optional[str] = None,
    subtitle: Optional[str] = None,
) -> Worksheet:
    """Builds a worksheet. Deterministic when a ``seed`` is given (random otherwise).

    ``difficulty`` is 1, 2, 3 or ``"mixed"`` (easy to hard across the sheet).
    """
    unique = list(dict.fromkeys(topics))
    if not unique:
        raise WorksheetOptionsError("Choose at least one topic")
    if len(unique) > 12:
        raise WorksheetOptionsError("Choose at most 12 topics")
    if isinstance(count, bool) or not isinstance(count, int) or count < 1 or count > 60:
        raise WorksheetOptionsError("A worksheet can have 1 to 60 questions")
    if str(difficulty) not in _DIFF_CODE:
        raise WorksheetOptionsError('difficulty must be 1, 2, 3 or "mixed"')
    objects = [get_topic(t) for t in unique]
    if seed is None:
        seed_value = secrets.randbits(32)
    elif isinstance(seed, str):
        seed_value = seed_from_string(seed)
    else:
        seed_value = to_uint32(seed)
    diff: Difficulty = difficulty if difficulty == "mixed" else int(difficulty)
    questions = generate_question_set(unique, count, seed_value, diff)
    final_title = (title or "").strip() or (objects[0].title if len(objects) == 1 else "Mixed math practice")
    final_subtitle = (subtitle or "").strip() or f"{count} questions · {_DIFF_LABEL[str(diff)]}"
    return Worksheet(
        id=encode_worksheet_id(unique, diff, count, seed_value),
        title=final_title,
        subtitle=final_subtitle,
        topics=unique,
        difficulty=diff,
        seed=seed_value,
        questions=questions,
    )


_ID_RE = re.compile(r"^([a-z0-9-]+(?:\.[a-z0-9-]+)*)_([emhx])([0-9]{1,2})_([0-9a-z]{1,7})$")


def parse_worksheet_id(worksheet_id: str) -> Optional[Dict[str, object]]:
    """Turns a worksheet ID back into the options that made it, or ``None`` if it is not valid."""
    m = _ID_RE.match(worksheet_id.strip())
    if not m:
        return None
    seed = int(m.group(4), 36)
    if seed > 0xFFFFFFFF:
        return None
    return {
        "topics": m.group(1).split("."),
        "difficulty": _CODE_DIFF[m.group(2)],
        "count": int(m.group(3)),
        "seed": seed,
    }


def worksheet_from_id(
    worksheet_id: str, title: Optional[str] = None, subtitle: Optional[str] = None
) -> Worksheet:
    """Recreates a worksheet from its ID (for "find this sheet again" links)."""
    options = parse_worksheet_id(worksheet_id)
    if options is None:
        raise WorksheetOptionsError(f'"{worksheet_id}" is not a valid worksheet ID')
    return create_worksheet(
        topics=options["topics"],  # type: ignore[arg-type]
        count=options["count"],  # type: ignore[arg-type]
        seed=options["seed"],  # type: ignore[arg-type]
        difficulty=options["difficulty"],  # type: ignore[arg-type]
        title=title,
        subtitle=subtitle,
    )
