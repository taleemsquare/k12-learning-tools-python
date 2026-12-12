"""The topic map: which skills come first, roughly when they are taught, and how they line up.

ORIGINAL MAPPING (CC BY 4.0) based on teaching judgement. ``us_grades`` and
``ccss`` (Common Core domain codes) reflect typical US placement. Placements for
England, Canada, Australia and IB are AGE-EQUIVALENT ESTIMATES derived from the
US band, not quotations of those curricula. Individual schools, states and
provinces often teach a topic a year earlier or later.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from .._data import load_json
from .systems import find_grade, resolve_system


@dataclass(frozen=True)
class Placement:
    """Where a topic typically falls in one system."""

    system: str
    from_grade: str
    to_grade: str
    strand: str
    #: ``typical-us-placement`` or ``age-equivalent-estimate``.
    method: str


@dataclass(frozen=True)
class CurriculumTopic:
    id: str
    #: ``math`` or ``english``.
    subject: str
    title: str
    strand: str
    us_grades: Tuple[int, int]
    #: Common Core domain codes, e.g. ``3.NF`` or ``A-REI``. Empty beyond Common Core.
    ccss: Tuple[str, ...]
    #: Topic IDs a learner should usually be secure in first.
    prerequisites: Tuple[str, ...]
    placements: Dict[str, Placement]

    @property
    def has_practice(self) -> bool:
        """True when ``taleemsquare.math`` can generate practice questions for this topic."""
        if self.subject != "math":
            return False
        from ..math import has_topic

        return has_topic(self.id)


def _build() -> List[CurriculumTopic]:
    out = []
    for t in load_json("curriculum.json")["topics"]:
        placements = {
            sid: Placement(sid, p["from"], p["to"], p["strand"], p["method"])
            for sid, p in t["placements"].items()
        }
        out.append(
            CurriculumTopic(
                id=t["id"],
                subject=t["subject"],
                title=t["title"],
                strand=t["strand"],
                us_grades=(t["usGrades"][0], t["usGrades"][1]),
                ccss=tuple(t["ccss"]),
                prerequisites=tuple(t["prerequisites"]),
                placements=placements,
            )
        )
    return out


TOPIC_MAP: List[CurriculumTopic] = _build()
_BY_ID: Dict[str, CurriculumTopic] = {t.id: t for t in TOPIC_MAP}

#: Strand names used by each system, for labelling our strands (estimates).
STRAND_LABELS: Dict[str, Dict[str, str]] = load_json("curriculum.json")["strandLabels"]


def get_curriculum_topic(topic_id: str) -> CurriculumTopic:
    topic = _BY_ID.get(topic_id)
    if topic is None:
        raise KeyError(f'Unknown curriculum topic "{topic_id}"')
    return topic


def place_topic(topic_id: str, system: str) -> Placement:
    """Where a topic typically falls in a system. Non-US placements are age-equivalent estimates."""
    return get_curriculum_topic(topic_id).placements[resolve_system(system)]


def topics_for_grade_level(
    system: str, code: str, subject: Optional[str] = None
) -> List[CurriculumTopic]:
    """Topics for a grade level in any system (matched by typical age)."""
    sid = resolve_system(system)
    level = find_grade(sid, code)
    if level is None:
        raise KeyError(f'Unknown grade "{code}" in {sid}')
    g = max(0, min(12, level.us_grade_by_age))
    return [
        t
        for t in TOPIC_MAP
        if t.us_grades[0] <= g <= t.us_grades[1] and (subject is None or t.subject == subject)
    ]


def order_topics(ids: List[str]) -> List[str]:
    """Prerequisites first (topological order), then by grade. Raises on a cycle."""
    wanted = set(ids)
    out: List[str] = []
    state: Dict[str, str] = {}

    def visit(tid: str) -> None:
        if state.get(tid) == "done":
            return
        if state.get(tid) == "visiting":
            raise ValueError(f'Prerequisite cycle at "{tid}"')
        state[tid] = "visiting"
        for p in get_curriculum_topic(tid).prerequisites:
            if p in wanted:
                visit(p)
        state[tid] = "done"
        out.append(tid)

    for tid in sorted(ids, key=lambda i: get_curriculum_topic(i).us_grades[0]):
        visit(tid)
    return out


def prerequisite_chain(topic_id: str) -> List[str]:
    """Every topic that must come before ``topic_id``, nearest first."""
    seen: Dict[str, None] = {}
    queue = list(get_curriculum_topic(topic_id).prerequisites)
    while queue:
        nxt = queue.pop(0)
        if nxt in seen:
            continue
        seen[nxt] = None
        queue.extend(get_curriculum_topic(nxt).prerequisites)
    return list(seen)


def next_topics(topic_id: str) -> List[CurriculumTopic]:
    """Topics that list ``topic_id`` as a prerequisite (what to learn next)."""
    return [t for t in TOPIC_MAP if topic_id in t.prerequisites]
