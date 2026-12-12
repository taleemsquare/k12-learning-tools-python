"""Reading passages, comprehension questions, word lists and US/UK spelling helpers.

Practice only: these tools do not diagnose dyslexia or any other learning difference.

Content is licensed CC BY 4.0. Credit: "Content from TaleemSquare K-12 Learning Tools
(https://github.com/taleemsquare/k12-learning-tools), CC BY 4.0".
"""

from .data import (
    ANTONYMS,
    ATTRIBUTION,
    BLEND_WORDS,
    CVC_WORDS,
    DIGRAPH_WORDS,
    GRAMMAR_ITEMS,
    MAGIC_E_PAIRS,
    PARTS_OF_SPEECH,
    SPELLING_WORDS,
    SYNONYMS,
    US_UK_SPELLINGS,
)
from .localize import is_accepted_spelling, localize_spelling
from .passages import (
    PASSAGES,
    Passage,
    PassageQuestion,
    get_passage,
    passage_questions,
    passage_text,
    passages_for_grade,
    word_count,
)

__all__ = [
    "ANTONYMS",
    "ATTRIBUTION",
    "BLEND_WORDS",
    "CVC_WORDS",
    "DIGRAPH_WORDS",
    "GRAMMAR_ITEMS",
    "MAGIC_E_PAIRS",
    "PARTS_OF_SPEECH",
    "PASSAGES",
    "SPELLING_WORDS",
    "SYNONYMS",
    "US_UK_SPELLINGS",
    "Passage",
    "PassageQuestion",
    "get_passage",
    "is_accepted_spelling",
    "localize_spelling",
    "passage_questions",
    "passage_text",
    "passages_for_grade",
    "word_count",
]
