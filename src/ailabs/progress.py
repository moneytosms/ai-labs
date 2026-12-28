"""Progress, derived from events. Pure functions: no files, no clock."""

from datetime import date, datetime, timedelta

from ailabs.course import Course, Exercise, Lesson, Question

REVIEW_DAYS = (1, 3, 7, 21, 60)


def _by_time(events: list[dict]) -> list[dict]:
    """Events in the order they happened. Merges can deliver them out of order."""
    return sorted(events, key=lambda e: datetime.fromisoformat(e["at"]))


def passed_ids(events: list[dict]) -> set[str]:
    """Exercises whose check has ever passed. A later failure does not undo it."""
    return {e["id"] for e in events if e["type"] == "check" and e["passed"]}


def lesson_done(lesson: Lesson, events: list[dict]) -> bool:
    """Every exercise passed and every quiz question answered correctly at least once."""
    passed = passed_ids(events)
    right = {e["id"] for e in events if e["type"] == "quiz" and e["passed"]}
    return all(ex.id in passed for ex in lesson.exercises) and all(
        q.id in right for q in lesson.quiz
    )


def next_exercise(course: Course, events: list[dict]) -> Exercise | None:
    """What to suggest next: the first unpassed exercise in the track worked on most recently,
    then in the other tracks in course order. None when everything is passed.
    """
    passed = passed_ids(events)
    tracks = list(course.tracks)
    if events:
        latest = _by_time(events)[-1]["id"].split("/")[0]
        tracks.sort(key=lambda t: t.id != latest)  # stable: recent track first, rest in order
    for track in tracks:
        for lesson in track.lessons:
            for ex in lesson.exercises:
                if ex.id not in passed:
                    return ex
    return None


def streak(events: list[dict], today: date) -> int:
    """Consecutive days with at least one "check" or "quiz" event, ending today or yesterday.

    Days are in the local timezone; events are stored in UTC.
    """
    days = {
        datetime.fromisoformat(e["at"]).astimezone().date()
        for e in events
        if e["type"] in ("check", "quiz")
    }
    day = today if today in days else today - timedelta(days=1)
    count = 0
    while day in days:
        count += 1
        day -= timedelta(days=1)
    return count


def due_questions(course: Course, events: list[dict], now: datetime) -> list[Question]:
    """Answered questions to ask again, most overdue first.

    Each run of n correct answers in a row schedules the next one REVIEW_DAYS[n-1] days after the
    last answer (the final interval repeats). A wrong answer resets the run and is due at once.
    Never-answered questions are not due. Ids no longer in the course are ignored.
    """
    known = {q.id for lesson in course.lessons for q in lesson.quiz}
    runs: dict[str, int] = {}
    due_at: dict[str, datetime] = {}
    for e in _by_time(events):
        qid = e["id"]
        if e["type"] != "quiz" or qid not in known:
            continue
        at = datetime.fromisoformat(e["at"])
        if e["passed"]:
            runs[qid] = runs.get(qid, 0) + 1
            wait = REVIEW_DAYS[min(runs[qid], len(REVIEW_DAYS)) - 1]
            due_at[qid] = at + timedelta(days=wait)
        else:
            runs[qid] = 0
            due_at[qid] = at
    overdue = sorted((t, qid) for qid, t in due_at.items() if t <= now)
    return [course.question(qid) for _, qid in overdue]
