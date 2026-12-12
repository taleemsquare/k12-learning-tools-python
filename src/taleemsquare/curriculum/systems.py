"""School systems and grade equivalence by typical age.

ORIGINAL MAPPING by TaleemSquare contributors (CC BY 4.0). It is a practical
guide, not an official document. Age cut-off dates, school entry ages and the
names of the first school year differ between states, provinces and schools.
Always check the official sources (see :data:`taleemsquare.curriculum.SOURCES`).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .._data import load_json

SYSTEM_IDS = ("us", "england", "canada", "australia", "ib")


@dataclass(frozen=True)
class GradeLevel:
    """One school year in one system."""

    system: str
    #: Short code, e.g. ``K``, ``G3``, ``Y4``, ``F``, ``MYP2``.
    code: str
    label: str
    #: Typical age at the start of the school year.
    typical_age_start: int
    #: The US grade that covers the same typical age band (K = 0, pre-K = -1).
    us_grade_by_age: int
    stage: str


@dataclass(frozen=True)
class SchoolSystem:
    id: str
    name: str
    countries: List[str]
    notes: str
    grades: List[GradeLevel]
    sources: List[str] = field(default_factory=list)


def _build() -> Dict[str, SchoolSystem]:
    raw = load_json("curriculum.json")["systems"]
    out: Dict[str, SchoolSystem] = {}
    for sid, s in raw.items():
        out[sid] = SchoolSystem(
            id=s["id"],
            name=s["name"],
            countries=list(s["countries"]),
            notes=s["notes"],
            grades=[
                GradeLevel(
                    system=g["system"],
                    code=g["code"],
                    label=g["label"],
                    typical_age_start=g["typicalAgeStart"],
                    us_grade_by_age=g["usGradeByAge"],
                    stage=g["stage"],
                )
                for g in s["grades"]
            ],
            sources=list(s["sources"]),
        )
    return out


SYSTEMS: Dict[str, SchoolSystem] = _build()

_UAE = load_json("curriculum.json")["uae"]
#: The UAE has no single curriculum: schools follow one of several systems.
UAE: Dict[str, object] = {
    "country": _UAE["country"],
    "notes": _UAE["notes"],
    "common_systems": list(_UAE["commonSystems"]),
    "sources": list(_UAE["sources"]),
}

#: Names people use for each system ("UK", "Australia", ...).
SYSTEM_ALIASES: Dict[str, str] = {
    "us": "us", "usa": "us", "america": "us", "american": "us", "united states": "us", "common core": "us",
    "uk": "england", "england": "england", "britain": "england", "british": "england", "gb": "england",
    "national curriculum": "england",
    "canada": "canada", "canadian": "canada", "ca": "canada",
    "australia": "australia", "australian": "australia", "au": "australia", "aus": "australia",
    "ib": "ib", "international baccalaureate": "ib",
    "uae": "us",
}


def resolve_system(name: str) -> str:
    """Turns ``"UK"``, ``"Australia"``, ``"us"`` ... into a system ID."""
    key = name.strip().lower()
    if key in SYSTEMS:
        return key
    if key in SYSTEM_ALIASES:
        return SYSTEM_ALIASES[key]
    raise ValueError(f'Unknown country or system "{name}". Try US, UK, Canada, Australia or IB.')


def find_grade(system: str, grade: str) -> Optional[GradeLevel]:
    """Finds a grade level by code (``G4``, ``Y5``, ``MYP2``) or by plain number (``5``)."""
    levels = SYSTEMS[system].grades
    text = str(grade).strip().lower()
    for g in levels:
        if g.code.lower() == text:
            return g
    if text.isdigit():
        number = int(text)
        for prefix in ("g", "y", "pyp-", "myp"):
            for g in levels:
                if g.code.lower() == f"{prefix}{number}":
                    return g
    if text in ("k", "kindergarten", "reception", "foundation", "r", "f", "0"):
        return levels[0]
    return None


def convert_grade(from_system: str, code: str, to_system: str) -> Optional[GradeLevel]:
    """The grade level in ``to_system`` that matches a grade code in ``from_system``, by typical age."""
    source = find_grade(from_system, code)
    if source is None:
        return None
    for g in SYSTEMS[to_system].grades:
        if g.us_grade_by_age == source.us_grade_by_age:
            return g
    return None


def grade_for_us_grade(system: str, us_grade: int) -> Optional[GradeLevel]:
    """The grade level in a system for a US grade (K = 0) by typical age."""
    for g in SYSTEMS[system].grades:
        if g.us_grade_by_age == us_grade:
            return g
    return None
