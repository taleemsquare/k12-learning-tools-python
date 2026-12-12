"""Step type shared by calculators and questions (kept separate to avoid import cycles)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional


@dataclass
class Step:
    """One line of a worked explanation."""

    text: str
    math: Optional[str] = None

    def to_dict(self) -> Dict[str, str]:
        out = {"text": self.text}
        if self.math is not None:
            out["math"] = self.math
        return out
