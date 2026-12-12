"""Decorator used by the topic modules to register generators."""

from __future__ import annotations

from typing import Callable, List, Tuple

from ..._rng import Random
from .models import QuestionBody, Topic

Generator = Callable[[Random, int], QuestionBody]


def registrar(into: List[Topic]) -> Callable[..., Callable[[Generator], Topic]]:
    def topic(
        id: str,
        title: str,
        strand: str,
        grades: Tuple[int, int],
        description: str,
    ) -> Callable[[Generator], Topic]:
        def wrap(fn: Generator) -> Topic:
            t = Topic(id, title, strand, grades, description, fn)
            into.append(t)
            return t

        return wrap

    return topic
