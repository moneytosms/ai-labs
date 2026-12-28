import dataclasses
import shutil

from ailabs.verify import THEORY_WORDS, verify_lesson

LESSON = "demo/01-adding"


def _word_problems(course, tmp_path, words):
    lesson = course.lesson(LESSON)
    path = tmp_path / "lesson"
    shutil.copytree(lesson.path, path)
    (path / "theory.md").write_text("word " * words)
    copy = dataclasses.replace(lesson, path=path)
    return [p for p in verify_lesson(copy) if "words" in p]


def test_theory_word_limit_is_2200():
    assert THEORY_WORDS == (500, 2200)


def test_theory_at_the_upper_limit_passes_the_word_check(course, tmp_path):
    assert _word_problems(course, tmp_path, THEORY_WORDS[1]) == []


def test_theory_over_the_upper_limit_fails_the_word_check(course, tmp_path):
    problems = _word_problems(course, tmp_path, THEORY_WORDS[1] + 1)
    assert problems == [f"{LESSON}: theory.md has 2201 words, expected (500, 2200)"]
