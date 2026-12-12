"""Official documents the mapping points to. Linked, never copied."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from .._data import load_json


@dataclass(frozen=True)
class Source:
    id: str
    title: str
    publisher: str
    url: str
    licence_note: str
    checked: str


SOURCES: List[Source] = [
    Source(s["id"], s["title"], s["publisher"], s["url"], s["licenceNote"], s["checked"])
    for s in load_json("curriculum.json")["sources"]
]

_BY_ID: Dict[str, Source] = {s.id: s for s in SOURCES}


def get_source(source_id: str) -> Source:
    try:
        return _BY_ID[source_id]
    except KeyError:
        raise KeyError(f'Unknown source "{source_id}"') from None
