"""An open K-12 topic map for Math and English.

82 topics with prerequisites, Common Core domain codes and grade equivalence
between the US, England, Canada, Australia and IB systems (by typical age), links
to official sources, and a homeschool plan generator with CSV and calendar export.

Original mapping, licensed CC BY 4.0 (data) and MIT (code). It is a guide, not an
official curriculum document. Content from TaleemSquare K-12 Learning Tools
(https://github.com/taleemsquare/k12-learning-tools), CC BY 4.0.
"""

from .._data import load_json
from .planner import (
    LearningPlan,
    PlanOptionsError,
    PlanSession,
    PlanWeek,
    create_learning_plan,
    plan_to_csv,
    plan_to_ics,
)
from .sources import SOURCES, Source, get_source
from .systems import (
    SYSTEM_IDS,
    SYSTEMS,
    UAE,
    GradeLevel,
    SchoolSystem,
    convert_grade,
    find_grade,
    grade_for_us_grade,
    resolve_system,
)
from .topics import (
    STRAND_LABELS,
    TOPIC_MAP,
    CurriculumTopic,
    Placement,
    get_curriculum_topic,
    next_topics,
    order_topics,
    place_topic,
    prerequisite_chain,
    topics_for_grade_level,
)

DATASET_VERSION: str = load_json("curriculum.json")["version"]

__all__ = [
    "DATASET_VERSION",
    "SOURCES",
    "STRAND_LABELS",
    "SYSTEMS",
    "SYSTEM_IDS",
    "TOPIC_MAP",
    "UAE",
    "CurriculumTopic",
    "GradeLevel",
    "LearningPlan",
    "Placement",
    "PlanOptionsError",
    "PlanSession",
    "PlanWeek",
    "SchoolSystem",
    "Source",
    "convert_grade",
    "create_learning_plan",
    "find_grade",
    "get_curriculum_topic",
    "get_source",
    "grade_for_us_grade",
    "next_topics",
    "order_topics",
    "place_topic",
    "plan_to_csv",
    "plan_to_ics",
    "prerequisite_chain",
    "resolve_system",
    "topics_for_grade_level",
]
