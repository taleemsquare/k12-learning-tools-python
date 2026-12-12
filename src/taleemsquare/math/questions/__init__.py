"""Question generator and answer checker for 73 K-12 math topics."""

from .check import CheckResult, check_answer, normalize_text, parse_clock
from .models import Question, QuestionBody, Topic
from .registry import (
    TOPICS,
    UnknownTopicError,
    generate_question,
    generate_question_set,
    get_topic,
    has_topic,
    question_from_id,
    topics_for_grade,
)

__all__ = [
    "TOPICS",
    "CheckResult",
    "Question",
    "QuestionBody",
    "Topic",
    "UnknownTopicError",
    "check_answer",
    "generate_question",
    "generate_question_set",
    "get_topic",
    "has_topic",
    "normalize_text",
    "parse_clock",
    "question_from_id",
    "topics_for_grade",
]
