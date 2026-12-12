"""American and British spelling helpers."""

from __future__ import annotations

import re
from typing import Dict, List, Tuple

from .data import US_UK_SPELLINGS

__all__ = ["is_accepted_spelling", "localize_spelling"]

_US_TO_UK: Dict[str, str] = {us: uk for us, uk in US_UK_SPELLINGS}
_UK_TO_US: Dict[str, str] = {uk: us for us, uk in US_UK_SPELLINGS}

# "practice"/"practise" and "program"/"programme" depend on meaning, so they are
# listed for teaching but never changed automatically.
_CONTEXT_DEPENDENT = {"practice", "practise", "program", "programme"}
_SUFFIXES: List[str] = ["s", "es", "ing", "d", "ed", "ation", "ations", "er", "ers"]


def _match_case(source: str, target: str) -> str:
    if source == source.upper():
        return target.upper()
    if source[0] == source[0].upper():
        return target[0].upper() + target[1:]
    return target


def localize_spelling(text: str, variant: str) -> str:
    """Converts common spellings between American (``en-US``) and British (``en-GB``) English.

    Keeps capitalisation. Plurals and -s/-ed/-ing endings of listed words are handled.

    >>> localize_spelling("The color of the center", "en-GB")
    'The colour of the centre'
    """
    if variant not in ("en-US", "en-GB"):
        raise ValueError('variant must be "en-US" or "en-GB"')
    table = _US_TO_UK if variant == "en-GB" else _UK_TO_US

    def replace(m: re.Match[str]) -> str:
        word = m.group(1)
        lower = word.lower()
        if lower in _CONTEXT_DEPENDENT:
            return word
        direct = table.get(lower)
        if direct:
            return _match_case(word, direct)
        for suffix in _SUFFIXES:
            if lower.endswith(suffix):
                stem = lower[: -len(suffix)]
                hit = table.get(stem) or table.get(stem + "e")
                if hit and stem not in _CONTEXT_DEPENDENT:
                    base = hit if stem in table else re.sub(r"e$", "", hit)
                    return _match_case(word, base + suffix)
        return word

    return re.sub(r"\b([A-Za-z]+)\b", replace, text, flags=re.ASCII)


def is_accepted_spelling(word: str, variant: str) -> bool:
    """True when the spelling is accepted in the given variant (e.g. ``color`` in ``en-US``)."""
    lower = word.lower()
    pair: Tuple[str, str] = next(((us, uk) for us, uk in US_UK_SPELLINGS if lower in (us, uk)), ("", ""))
    if pair == ("", ""):
        return True
    return pair[0] == lower if variant == "en-US" else pair[1] == lower


