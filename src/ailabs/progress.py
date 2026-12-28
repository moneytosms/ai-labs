"""Progress, derived from events. Pure functions: no files, no clock."""

from datetime import date, datetime

from ailabs.course import Course, Exercise, Lesson, Question

REVIEW_DAYS = (1, 3, 7, 21, 60)


def passed_ids(events: list[dict]) -> set[str]:
    """Exercises whose check has ever passed. A later failure does not undo it."""
    raise NotImplementedError


def lesson_done(lesson: Lesson, events: list[dict]) -> bool:
    """Every exercise passed and every quiz question answered correctly at least once."""
    raise NotImplementedError


def next_exercise(course: Course, events: list[dict]) -> Exercise | None:
    """What to suggest next: the first unpassed exercise in the track worked on most recently,
    then in the other tracks in course order. None when everything is passed.
    """
    raise NotImplementedError


def streak(events: list[dict], today: date) -> int:
    """Consecutive days with at least one "check" or "quiz" event, ending today or yesterday.

    Days are in the local timezone; events are stored in UTC.
    """
    raise NotImplementedError


def due_questions(course: Course, events: list[dict], now: datetime) -> list[Question]:
    """Answered questions to ask again, most overdue first.

    Each run of n correct answers in a row schedules the next one REVIEW_DAYS[n-1] days after the
    last answer (the final interval repeats). A wrong answer resets the run and is due at once.
    Never-answered questions are not due. Ids no longer in the course are ignored.
    """
    raise NotImplementedError
