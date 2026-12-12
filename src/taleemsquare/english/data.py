"""Word lists and grammar items (CC BY 4.0), loaded from ``data/words.json``."""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from .._data import load_json

_W = load_json("words.json")

#: The credit to give when you reuse this content.
ATTRIBUTION: str = _W["attribution"]

CVC_WORDS: Dict[str, List[str]] = _W["CVC_WORDS"]
DIGRAPH_WORDS: Dict[str, List[str]] = _W["DIGRAPH_WORDS"]
BLEND_WORDS: Dict[str, List[str]] = _W["BLEND_WORDS"]
MAGIC_E_PAIRS: List[Tuple[str, str]] = [(a, b) for a, b in _W["MAGIC_E_PAIRS"]]
SYNONYMS: List[Dict[str, Any]] = _W["SYNONYMS"]
ANTONYMS: List[Dict[str, Any]] = _W["ANTONYMS"]
PARTS_OF_SPEECH: List[Dict[str, Any]] = _W["PARTS_OF_SPEECH"]
GRAMMAR_ITEMS: List[Dict[str, Any]] = _W["GRAMMAR_ITEMS"]
SPELLING_WORDS: List[Dict[str, Any]] = _W["SPELLING_WORDS"]
#: ``(american, british)`` spelling pairs.
US_UK_SPELLINGS: List[Tuple[str, str]] = [(a, b) for a, b in _W["US_UK_SPELLINGS"]]
