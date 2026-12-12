"""Deterministic random numbers (mulberry32), identical to the TypeScript engine."""

from __future__ import annotations

import math
from typing import List, Sequence, TypeVar

from ._jsnum import UINT32, Number, to_uint32

T = TypeVar("T")


class Random:
    """Small seeded generator. The same seed always gives the same sequence.

    The algorithm is mulberry32 (public domain), the same one the TypeScript
    packages use, so a seed reproduces the same questions in both editions.
    """

    __slots__ = ("seed", "_state")

    def __init__(self, seed: Number) -> None:
        if isinstance(seed, float) and not math.isfinite(seed):
            raise ValueError("seed must be a finite number")
        self.seed: int = to_uint32(seed)
        self._state: int = self.seed

    def next(self) -> float:
        """Float in [0, 1)."""
        self._state = (self._state + 0x6D2B79F5) & UINT32
        t = self._state
        t = ((t ^ (t >> 15)) * (t | 1)) & UINT32
        t ^= (t + (((t ^ (t >> 7)) * (t | 61)) & UINT32)) & UINT32
        return ((t ^ (t >> 14)) & UINT32) / 4294967296

    def int(self, low: int, high: int) -> int:
        """Integer in [low, high], both inclusive."""
        if high < low:
            raise ValueError(f"empty range {low}..{high}")
        return low + math.floor(self.next() * (high - low + 1))

    def non_zero(self, low: int, high: int) -> int:
        """Non-zero integer in [low, high]."""
        if low == 0 and high == 0:
            raise ValueError("range contains only zero")
        while True:
            value = self.int(low, high)
            if value != 0:
                return value

    def pick(self, items: Sequence[T]) -> T:
        if len(items) == 0:
            raise ValueError("cannot pick from an empty list")
        return items[self.int(0, len(items) - 1)]

    def shuffle(self, items: Sequence[T]) -> List[T]:
        copy = list(items)
        for i in range(len(copy) - 1, 0, -1):
            j = self.int(0, i)
            copy[i], copy[j] = copy[j], copy[i]
        return copy

    def chance(self, probability: float) -> bool:
        return self.next() < probability


def create_random(seed: Number) -> Random:
    return Random(seed)


def seed_from_string(text: str) -> int:
    """Turns any text (a date, a worksheet ID) into a 32-bit seed (FNV-1a over UTF-16 units)."""
    h = 0x811C9DC5
    raw = text.encode("utf-16-le", "surrogatepass")
    for i in range(0, len(raw), 2):
        h ^= raw[i] | (raw[i + 1] << 8)
        h = (h * 0x01000193) & UINT32
    return h


def derive_seed(seed: Number, index: int) -> int:
    """Independent seed for item ``index`` of a set."""
    return seed_from_string(f"{to_uint32(seed)}:{index}")
