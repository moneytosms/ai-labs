import dataclasses

import pytest

from ailabs.course import ContentError, Stage, load_course
from ailabs.verify import verify_lesson, verify_path

LESSON = "demo/01-adding"


def test_path_follows_stages_then_adds_the_rest(course):
    first = course.lessons[0]
    second = dataclasses.replace(first, id="demo/02-more", needs=[first.id])
    tracks = [dataclasses.replace(course.tracks[0], lessons=[first, second])]
    planned = dataclasses.replace(course, tracks=tracks, stages=[Stage("s", "s", [second])])
    assert [x.id for x in planned.path] == [second.id, first.id]
    assert verify_path(planned) == [
        f"{first.id}: not placed in path.toml",
        f"{second.id}: needs {first.id}, which comes later",
    ]
    good = dataclasses.replace(planned, stages=[Stage("s", "s", [first, second])])
    assert verify_path(good) == []
    lost = dataclasses.replace(first, needs=["demo/99-gone"])
    tracks = [dataclasses.replace(course.tracks[0], lessons=[lost])]
    gone = dataclasses.replace(course, tracks=tracks, stages=[Stage("s", "s", [lost])])
    assert verify_path(gone) == [f"{first.id}: needs demo/99-gone, which does not exist"]


def test_path_naming_a_missing_lesson_is_an_error(tmp_path):
    stage = '[[stage]]\ntitle = "t"\nsummary = "s"\nlessons = ["demo/99-gone"]\n'
    (tmp_path / "path.toml").write_text(stage)
    with pytest.raises(ContentError, match="demo/99-gone"):
        load_course(tmp_path)


def test_lessons_need_terms_and_an_easy_start(course):
    lesson = course.lesson(LESSON)
    hard = dataclasses.replace(lesson.exercises[0], minutes=25)
    lesson = dataclasses.replace(lesson, terms=[], exercises=[hard, *lesson.exercises[1:]])
    problems = " ".join(verify_lesson(lesson))
    assert "[[term]]" in problems and "warm-up" in problems
