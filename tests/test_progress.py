import time
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest

from ailabs.course import Course, Exercise, Lesson, Track
from ailabs.progress import (
    REVIEW_DAYS,
    due_questions,
    lesson_done,
    next_exercise,
    passed_ids,
    streak,
)

LESSON = "demo/01-adding"
EX = {slug: f"{LESSON}/{slug}" for slug in ("build-add", "debug-add", "review-add", "design-add")}
Q = {qid: f"{LESSON}#{qid}" for qid in ("q1", "q2", "q3")}


def ev(kind: str, at: str, id: str, passed: bool | None = None) -> dict:
    event = {"at": at, "type": kind, "id": id}
    if passed is not None:
        event["passed"] = passed
    return event


def check(at: str, id: str, passed: bool) -> dict:
    return ev("check", at, id, passed)


def quiz(at: str, id: str, passed: bool) -> dict:
    return ev("quiz", at, id, passed)


def make_course(*tracks: tuple[str, int]) -> Course:
    """One lesson per track with n exercises each, no files needed."""
    built = []
    for order, (tid, n) in enumerate(tracks, start=1):
        lesson_id = f"{tid}/01-lesson"
        exercises = [
            Exercise(f"{lesson_id}/ex{i}", "build", f"ex{i}", 5, Path("unused"))
            for i in range(1, n + 1)
        ]
        lesson = Lesson(lesson_id, "L", "s", 10, Path("unused"), [], [], [], exercises)
        built.append(Track(tid, tid, "s", order, [lesson]))
    return Course(built)


# passed_ids


def test_passed_ids_counts_only_passing_checks():
    events = [
        check("2026-12-01T10:00:00Z", EX["build-add"], True),
        check("2026-12-01T10:01:00Z", EX["debug-add"], False),
        ev("open", "2026-12-01T10:02:00Z", EX["review-add"]),
        quiz("2026-12-01T10:03:00Z", Q["q1"], True),
    ]
    assert passed_ids(events) == {EX["build-add"]}


def test_a_later_failure_does_not_undo_a_pass():
    events = [
        check("2026-12-01T10:00:00Z", EX["build-add"], True),
        check("2026-12-01T10:05:00Z", EX["build-add"], False),
    ]
    assert passed_ids(events) == {EX["build-add"]}


def test_passed_ids_of_no_events_is_empty():
    assert passed_ids([]) == set()


# lesson_done


def test_lesson_done_needs_every_exercise_and_every_question_right(course):
    lesson = course.lesson(LESSON)
    events = [check("2026-12-01T10:00:00Z", EX[s], True) for s in EX]
    assert not lesson_done(lesson, events)
    events += [
        quiz("2026-12-01T10:01:00Z", Q["q1"], True),
        quiz("2026-12-01T10:02:00Z", Q["q2"], True),
    ]
    assert not lesson_done(lesson, events)
    events.append(quiz("2026-12-01T10:03:00Z", Q["q3"], True))
    assert lesson_done(lesson, events)


def test_a_wrong_answer_does_not_count_but_a_later_right_one_does(course):
    lesson = course.lesson(LESSON)
    events = [check("2026-12-01T10:00:00Z", EX[s], True) for s in EX]
    events += [
        quiz("2026-12-01T10:01:00Z", Q["q1"], True),
        quiz("2026-12-01T10:02:00Z", Q["q2"], True),
        quiz("2026-12-01T10:03:00Z", Q["q3"], False),
    ]
    assert not lesson_done(lesson, events)
    events.append(quiz("2026-12-02T10:00:00Z", Q["q3"], True))
    assert lesson_done(lesson, events)


def test_quiz_answers_do_not_pass_exercises(course):
    lesson = course.lesson(LESSON)
    events = [quiz("2026-12-01T10:00:00Z", Q[q], True) for q in Q]
    assert not lesson_done(lesson, events)


# next_exercise


def test_no_events_suggests_the_first_exercise_in_course_order(course):
    assert next_exercise(course, []).id == EX["build-add"]


def test_none_when_everything_is_passed(course):
    events = [check("2026-12-01T10:00:00Z", EX[s], True) for s in EX]
    assert next_exercise(course, events) is None


def test_suggests_the_first_unpassed_exercise_in_the_recent_track():
    course = make_course(("alpha", 2), ("beta", 3))
    events = [
        check("2026-12-01T10:00:00Z", "alpha/01-lesson/ex1", True),
        check("2026-12-01T11:00:00Z", "beta/01-lesson/ex1", True),
    ]
    # beta was worked on last, so its next exercise wins even though alpha is earlier in the course
    assert next_exercise(course, events).id == "beta/01-lesson/ex2"


def test_recency_is_by_time_not_by_file_order():
    course = make_course(("alpha", 2), ("beta", 2))
    events = [
        check("2026-12-01T11:00:00Z", "beta/01-lesson/ex1", True),
        check(
            "2026-12-01T10:00:00Z", "alpha/01-lesson/ex1", True
        ),  # appended later, happened earlier
    ]
    assert next_exercise(course, events).id == "beta/01-lesson/ex2"


def test_moves_on_along_the_path_then_returns_to_what_was_skipped():
    course = make_course(("alpha", 2), ("beta", 1), ("gamma", 1))
    events = [check("2026-12-01T10:00:00Z", "beta/01-lesson/ex1", True)]
    assert next_exercise(course, events).id == "gamma/01-lesson/ex1"
    events.append(check("2026-12-01T11:00:00Z", "gamma/01-lesson/ex1", True))
    assert next_exercise(course, events).id == "alpha/01-lesson/ex1"


def test_unknown_track_in_events_falls_back_to_course_order():
    course = make_course(("alpha", 1), ("beta", 1))
    events = [check("2026-12-01T10:00:00Z", "gone/01-lesson/ex1", True)]
    assert next_exercise(course, events).id == "alpha/01-lesson/ex1"


def test_open_events_count_as_working_on_a_track():
    course = make_course(("alpha", 2), ("beta", 2))
    events = [ev("open", "2026-12-01T10:00:00Z", "beta/01-lesson/ex1")]
    assert next_exercise(course, events).id == "beta/01-lesson/ex1"


# streak


def test_no_events_is_zero():
    assert streak([], date(2026, 12, 28)) == 0


def test_counts_consecutive_days_ending_today():
    events = [
        check("2026-12-26T12:00:00Z", EX["build-add"], True),
        quiz("2026-12-27T12:00:00Z", Q["q1"], True),
        check("2026-12-28T12:00:00Z", EX["debug-add"], False),
    ]
    assert streak(events, date(2026, 12, 28)) == 3


def test_a_streak_ending_yesterday_still_counts():
    events = [check("2026-12-27T12:00:00Z", EX["build-add"], True)]
    assert streak(events, date(2026, 12, 28)) == 1


def test_a_gap_ends_the_streak():
    events = [
        check("2026-12-25T12:00:00Z", EX["build-add"], True),
        check("2026-12-27T12:00:00Z", EX["debug-add"], True),
        check("2026-12-28T12:00:00Z", EX["review-add"], True),
    ]
    assert streak(events, date(2026, 12, 28)) == 2


def test_nothing_today_or_yesterday_is_zero():
    events = [check("2026-12-25T12:00:00Z", EX["build-add"], True)]
    assert streak(events, date(2026, 12, 28)) == 0


def test_open_events_do_not_count_as_study():
    events = [ev("open", "2026-12-28T12:00:00Z", EX["build-add"])]
    assert streak(events, date(2026, 12, 28)) == 0


@pytest.fixture
def local_tz(monkeypatch):
    def use(name: str) -> None:
        monkeypatch.setenv("TZ", name)
        time.tzset()

    yield use
    monkeypatch.undo()
    time.tzset()


def test_days_are_local_not_utc(local_tz):
    # Asia/Kolkata is UTC+05:30. 18:31 UTC on the 28th is 00:01 on the 29th locally.
    local_tz("Asia/Kolkata")
    events = [check("2026-12-28T18:31:00Z", EX["build-add"], True)]
    assert streak(events, date(2026, 12, 29)) == 1
    assert streak(events, date(2026, 12, 28)) == 0


def test_an_event_just_before_local_midnight_belongs_to_that_day(local_tz):
    # 18:29 UTC is 23:59 on the 28th in Kolkata, so it is still the 28th.
    local_tz("Asia/Kolkata")
    events = [check("2026-12-28T18:29:00Z", EX["build-add"], True)]
    assert streak(events, date(2026, 12, 28)) == 1
    assert streak(events, date(2026, 12, 29)) == 1
    assert streak(events, date(2026, 12, 30)) == 0


def test_the_same_event_is_on_a_different_day_in_utc(local_tz):
    local_tz("UTC")
    events = [check("2026-12-28T18:31:00Z", EX["build-add"], True)]
    assert streak(events, date(2026, 12, 28)) == 1


# due_questions

NOW = datetime(2026, 12, 31, 12, 0, tzinfo=UTC)


def test_never_answered_questions_are_not_due(course):
    assert due_questions(course, [], NOW) == []


def test_one_correct_answer_is_due_a_day_later(course):
    events = [quiz("2026-12-01T10:00:00Z", Q["q1"], True)]
    before = datetime(2026, 12, 2, 9, 59, tzinfo=UTC)
    at_due = datetime(2026, 12, 2, 10, 0, tzinfo=UTC)
    assert due_questions(course, events, before) == []
    assert [q.id for q in due_questions(course, events, at_due)] == [Q["q1"]]


@pytest.mark.parametrize("n", range(1, 8))  # n = 6 and 7 check the final interval repeats
def test_each_correct_answer_in_a_run_waits_longer(course, n):
    start = datetime(2026, 1, 1, tzinfo=UTC)
    events = [
        quiz((start + timedelta(days=i)).strftime("%Y-%m-%dT%H:%M:%SZ"), Q["q1"], True)
        for i in range(n)
    ]
    last = start + timedelta(days=n - 1)
    wait = REVIEW_DAYS[min(n, len(REVIEW_DAYS)) - 1]
    assert due_questions(course, events, last + timedelta(days=wait, seconds=-1)) == []
    assert [q.id for q in due_questions(course, events, last + timedelta(days=wait))] == [Q["q1"]]


def test_a_wrong_answer_is_due_at_once_and_resets_the_run(course):
    events = [
        quiz("2026-12-01T10:00:00Z", Q["q1"], True),
        quiz("2026-12-02T10:00:00Z", Q["q1"], True),
        quiz("2026-12-05T10:00:00Z", Q["q1"], True),
        quiz("2026-12-10T10:00:00Z", Q["q1"], False),
    ]
    due_at_wrong = datetime(2026, 12, 10, 10, 0, tzinfo=UTC)
    assert [q.id for q in due_questions(course, events, due_at_wrong)] == [Q["q1"]]
    # after a wrong answer the next correct one starts a fresh run: one day
    events.append(quiz("2026-12-11T10:00:00Z", Q["q1"], True))
    assert due_questions(course, events, datetime(2026, 12, 11, 23, tzinfo=UTC)) == []
    assert [
        q.id for q in due_questions(course, events, datetime(2026, 12, 12, 10, tzinfo=UTC))
    ] == [Q["q1"]]


def test_most_overdue_comes_first(course):
    events = [
        quiz("2026-12-01T10:00:00Z", Q["q2"], True),  # due 2 Dec
        quiz("2026-12-01T10:00:00Z", Q["q1"], True),  # due 2 Dec, same time
        quiz("2026-12-03T10:00:00Z", Q["q3"], False),  # due 3 Dec, wrong answer
    ]
    ids = [q.id for q in due_questions(course, events, NOW)]
    assert ids == [Q["q1"], Q["q2"], Q["q3"]]  # q1 and q2 tie on 2 Dec, sorted by id


def test_events_out_of_order_give_the_same_schedule(course):
    events = [
        quiz("2026-12-01T10:00:00Z", Q["q1"], True),
        quiz("2026-12-04T10:00:00Z", Q["q1"], True),
        quiz("2026-12-02T10:00:00Z", Q["q1"], True),
    ]
    # three right in a row, last on 4 Dec: next due 7 days later, on 11 Dec
    assert due_questions(course, events, datetime(2026, 12, 11, 9, 59, tzinfo=UTC)) == []
    assert [
        q.id for q in due_questions(course, events, datetime(2026, 12, 11, 10, tzinfo=UTC))
    ] == [Q["q1"]]


def test_unknown_question_ids_are_ignored(course):
    events = [quiz("2026-12-01T10:00:00Z", "gone/01-x#q9", False)]
    assert due_questions(course, events, NOW) == []


def test_check_events_are_not_questions(course):
    events = [check("2026-12-01T10:00:00Z", EX["build-add"], False)]
    assert due_questions(course, events, NOW) == []
