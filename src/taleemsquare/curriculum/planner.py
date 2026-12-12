"""Learning plan and homeschool schedule generator.

Plans are built locally from the topic map; nothing is uploaded. This is a
planning aid, not an accredited programme of study.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any, Dict, List, Optional, Sequence

from .systems import SYSTEMS, find_grade, resolve_system
from .topics import get_curriculum_topic, order_topics, topics_for_grade_level


class PlanOptionsError(ValueError):
    """The plan options are not valid."""


@dataclass
class PlanSession:
    day: int
    subject: str
    topic_id: str
    topic_title: str
    minutes: int
    #: ``learn``, ``practise``, ``review`` or ``check``.
    activity: str
    date: Optional[str] = None


@dataclass
class PlanWeek:
    week: int
    focus: str = ""
    sessions: List[PlanSession] = field(default_factory=list)
    start_date: Optional[str] = None


@dataclass
class LearningPlan:
    title: str
    system: str
    grade: str
    grade_label: str
    weeks: List[PlanWeek]
    disclaimer: str

    def to_csv(self) -> str:
        """CSV for spreadsheets (Excel, Google Sheets, Numbers)."""
        return plan_to_csv(self)

    def to_ics(self, start_time: str = "16:00", uid_domain: str = "k12-learning-tools.local") -> str:
        """iCalendar text. The plan needs a ``start_date``."""
        return plan_to_ics(self, start_time=start_time, uid_domain=uid_domain)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "system": self.system,
            "grade": self.grade,
            "grade_label": self.grade_label,
            "disclaimer": self.disclaimer,
            "weeks": [
                {
                    "week": w.week,
                    "start_date": w.start_date,
                    "focus": w.focus,
                    "sessions": [
                        {
                            "day": s.day,
                            "date": s.date,
                            "subject": s.subject,
                            "topic_id": s.topic_id,
                            "topic_title": s.topic_title,
                            "minutes": s.minutes,
                            "activity": s.activity,
                        }
                        for s in w.sessions
                    ],
                }
                for w in self.weeks
            ],
        }


def _add_days(iso: str, days: int) -> str:
    try:
        return (date.fromisoformat(iso) + timedelta(days=days)).isoformat()
    except ValueError as exc:
        raise PlanOptionsError("start_date must be a real date in the form YYYY-MM-DD") from exc


def _is_int(v: object) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def create_learning_plan(
    system: str,
    grade: str,
    subjects: Sequence[str],
    weeks: int,
    days_per_week: int,
    minutes_per_session: int,
    start_date: Optional[str] = None,
    review_every: int = 6,
    include_review: bool = True,
) -> LearningPlan:
    """Builds a week-by-week plan.

    Each topic gets a "learn" day followed by "practise" days, topics follow
    prerequisite order, and review weeks revisit earlier topics. The last
    session of each topic is a short "check".

    ``system`` is ``us``, ``england``, ``canada``, ``australia`` or ``ib`` (``UK`` etc. also work);
    ``grade`` is that system's code (``G4``, ``Y5``, ``F``, ``MYP2``) or a plain number.
    """
    try:
        sid = resolve_system(system)
    except ValueError as exc:
        raise PlanOptionsError(str(exc)) from exc
    if not _is_int(weeks) or weeks < 1 or weeks > 52:
        raise PlanOptionsError("weeks must be 1 to 52")
    if not _is_int(days_per_week) or days_per_week < 1 or days_per_week > 7:
        raise PlanOptionsError("days_per_week must be 1 to 7")
    if not _is_int(minutes_per_session) or minutes_per_session < 10 or minutes_per_session > 120:
        raise PlanOptionsError("minutes_per_session must be 10 to 120")
    if len(subjects) == 0:
        raise PlanOptionsError("Choose at least one subject")
    for s in subjects:
        if s not in ("math", "english"):
            raise PlanOptionsError('subjects must be "math" and/or "english"')
    if start_date and not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", start_date):
        raise PlanOptionsError("start_date must be YYYY-MM-DD")
    level = find_grade(sid, grade)
    if level is None:
        raise PlanOptionsError(f'Unknown grade "{grade}" for {SYSTEMS[sid].name}')

    plan_weeks = [
        PlanWeek(
            week=i + 1,
            start_date=_add_days(start_date, i * 7) if start_date else None,
        )
        for i in range(weeks)
    ]

    for subject in subjects:
        current = [t.id for t in topics_for_grade_level(sid, level.code, subject)]
        prev_level = next(
            (g for g in SYSTEMS[sid].grades if g.us_grade_by_age == level.us_grade_by_age - 1), None
        )
        previous: List[str] = []
        if include_review and prev_level is not None:
            previous = [
                t.id
                for t in topics_for_grade_level(sid, prev_level.code, subject)
                if t.id not in current
            ][:3]
        ordered = [*order_topics(previous), *order_topics(current)]
        if not ordered:
            continue

        teaching_weeks = [w for w in plan_weeks if not (review_every > 0 and w.week % review_every == 0)]
        total_days = len(teaching_weeks) * days_per_week
        per_topic = max(1, total_days // len(ordered))
        done: List[str] = []
        topic_index = 0
        day_on_topic = 0

        for w in plan_weeks:
            is_review = review_every > 0 and w.week % review_every == 0
            for day in range(1, days_per_week + 1):
                if is_review:
                    if not done:
                        continue
                    topic_id = done[(w.week + day) % len(done)]
                    activity = "review"
                else:
                    topic_id = ordered[topic_index % len(ordered)]
                    activity = (
                        "learn"
                        if day_on_topic == 0
                        else "check"
                        if day_on_topic == per_topic - 1
                        else "practise"
                    )
                    day_on_topic += 1
                    if day_on_topic >= per_topic:
                        if topic_id not in done:
                            done.append(topic_id)
                        day_on_topic = 0
                        topic_index += 1
                w.sessions.append(
                    PlanSession(
                        day=day,
                        date=_add_days(w.start_date, day - 1) if w.start_date else None,
                        subject=subject,
                        topic_id=topic_id,
                        topic_title=get_curriculum_topic(topic_id).title,
                        minutes=minutes_per_session,
                        activity=activity,
                    )
                )

    for w in plan_weeks:
        titles = list(dict.fromkeys(s.topic_title for s in w.sessions if s.activity != "review"))
        if w.sessions and all(s.activity == "review" for s in w.sessions):
            w.focus = "Review week"
        else:
            w.focus = " · ".join(titles[:3])
        w.sessions.sort(key=lambda s: (s.day, s.subject))

    names = " & ".join("Math" if s == "math" else "English" for s in subjects)
    return LearningPlan(
        title=f"{level.label} {names} plan ({weeks} weeks)",
        system=sid,
        grade=level.code,
        grade_label=level.label,
        weeks=plan_weeks,
        disclaimer=(
            "This plan is generated from an open topic map and is a starting point only. It is not an "
            "accredited curriculum. Adjust the pace to your child, and check your local or school requirements."
        ),
    )


def _csv_cell(value: object) -> str:
    text = str(value)
    # Neutralise spreadsheet formulas and quote when needed.
    safe = f"'{text}" if re.match(r"^[=+\-@\t\r]", text) else text
    if re.search(r'[",\n]', safe):
        return '"' + safe.replace('"', '""') + '"'
    return safe


def plan_to_csv(plan: LearningPlan) -> str:
    """CSV for spreadsheets (Excel, Google Sheets, Numbers). Formula-looking cells are neutralised."""
    rows: List[List[str]] = [["Week", "Day", "Date", "Subject", "Topic", "Activity", "Minutes"]]
    for w in plan.weeks:
        for s in w.sessions:
            rows.append(
                [str(w.week), str(s.day), s.date or "", s.subject, s.topic_title, s.activity, str(s.minutes)]
            )
    return "\r\n".join(",".join(_csv_cell(c) for c in r) for r in rows)


def plan_to_ics(
    plan: LearningPlan, start_time: str = "16:00", uid_domain: str = "k12-learning-tools.local"
) -> str:
    """iCalendar (.ics) so the plan can be imported into a calendar app. Needs a ``start_date``."""
    time = start_time.replace(":", "")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//TaleemSquare//k12-learning-tools//EN",
        "CALSCALE:GREGORIAN",
    ]

    def esc(t: str) -> str:
        return re.sub(r"[\;,]", lambda m: "\\" + m.group(0), t).replace("\n", "\\n")

    for w in plan.weeks:
        for s in w.sessions:
            if not s.date:
                raise PlanOptionsError("Add a start_date to the plan to export a calendar")
            day = s.date.replace("-", "")
            subject = "Math" if s.subject == "math" else "English"
            lines += [
                "BEGIN:VEVENT",
                f"UID:{plan.grade}-{w.week}-{s.day}-{s.subject}@{uid_domain}",
                f"DTSTAMP:{day}T000000Z",
                f"DTSTART:{day}T{time}00",
                f"DURATION:PT{s.minutes}M",
                f"SUMMARY:{esc(f'{subject}: {s.topic_title} ({s.activity})')}",
                "END:VEVENT",
            ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines)
