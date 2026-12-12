"""Loads the JSON datasets that ship inside the package (no network access, ever)."""

from __future__ import annotations

import json
from functools import cache
from importlib.resources import files
from typing import Any, Dict


@cache
def load_json(name: str) -> Dict[str, Any]:
    """Reads ``taleemsquare/data/<name>`` and returns the parsed JSON."""
    text = (files("taleemsquare") / "data" / name).read_text(encoding="utf-8")
    data: Dict[str, Any] = json.loads(text)
    return data
