import shutil

import pytest

from ailabs import checks
from ailabs.checks import check
from ailabs.verify import verify_exercise, verify_lesson

LESSON = "demo/01-adding"


def test_fixture_course_passes_the_gate(course):
    lesson = course.lesson(LESSON)
    assert verify_lesson(lesson) == []
    assert [p for ex in lesson.exercises for p in verify_exercise(ex)] == []


def test_gate_rejects_a_starter_that_already_passes(course, tmp_path):
    ex = course.exercise(f"{LESSON}/build-add")
    copy = tmp_path / "ex"
    shutil.copytree(ex.path, copy)
    shutil.copytree(copy / "solution", copy / "starter", dirs_exist_ok=True)
    broken = type(ex)(ex.id, ex.kind, ex.title, ex.minutes, copy, ex.hints)
    assert "already passes" in verify_exercise(broken)[0]


def test_edited_tests_in_the_workspace_are_ignored(course, tmp_path):
    ex = course.exercise(f"{LESSON}/build-add")
    work = tmp_path / "work"
    shutil.copytree(ex.starter, work)
    (work / "test_calc.py").write_text("def test_nothing():\n    pass\n")
    assert not check(ex, work).passed


def test_endless_loop_is_stopped(course, tmp_path, monkeypatch):
    monkeypatch.setattr(checks, "TIMEOUT_SECONDS", 2)
    ex = course.exercise(f"{LESSON}/build-add")
    (tmp_path / "work").mkdir()
    (tmp_path / "work" / "calc.py").write_text("while True:\n    pass\n")
    result = check(ex, tmp_path / "work")
    assert not result.passed and "Stopped after 2s" in result.summary


@pytest.mark.parametrize(
    ("answer", "passed"),
    [
        ('[[finding]]\nfile = "calc.py"\nline = 2\nwhy = "shared mutable default list"', True),
        ('[[finding]]\nfile = "calc.py"\nline = 2\nwhy = "bad"', False),
        ('[[finding]]\nfile = "calc.py"\nline = 3\nwhy = "shared mutable default list"', False),
        ("not toml", False),
        ("finding = 3", False),
    ],
)
def test_review(course, tmp_path, answer, passed):
    (tmp_path / "answer.toml").write_text(answer)
    assert check(course.exercise(f"{LESSON}/review-add"), tmp_path).passed is passed


def test_review_rejects_marking_every_line(course, tmp_path):
    finding = '[[finding]]\nfile = "calc.py"\nline = {}\nwhy = "this line looks suspicious"\n'
    (tmp_path / "answer.toml").write_text("".join(finding.format(n) for n in range(1, 7)))
    assert not check(course.exercise(f"{LESSON}/review-add"), tmp_path).passed


def test_design_needs_words_and_all_grades(course, tmp_path):
    ex = course.exercise(f"{LESSON}/design-add")
    (tmp_path / "design.md").write_text("# Title words do not count\n<!-- nor\nthis -->\n")
    assert "0 words" in check(ex, tmp_path).summary
    (tmp_path / "design.md").write_text("one two three four five")
    (tmp_path / "grades.toml").write_text('[grades]\noverflow = "met"')
    result = check(ex, tmp_path)
    assert result.summary == "1 of 2 criteria graded"
    assert "Not graded yet: errors. Handles bad input" in result.details
    (tmp_path / "grades.toml").write_text('[grades]\nspeed = "met"')
    assert "There is no criterion called speed" in check(ex, tmp_path).details
    (tmp_path / "grades.toml").write_text('[grades]\noverflow = "met"\nerrors = "missed"')
    assert check(ex, tmp_path).passed


def test_first_failure_shows_one_problem(course, tmp_path):
    ex = course.exercise(f"{LESSON}/debug-add")
    shutil.copytree(ex.path, tmp_path / "ex")
    tests = tmp_path / "ex" / "tests" / "test_calc.py"
    tests.write_text(tests.read_text() + "\n\ndef test_second():\n    assert add(5, 5) == 10\n")
    two = type(ex)(ex.id, ex.kind, ex.title, ex.minutes, tmp_path / "ex", ex.hints)
    result = check(two, two.starter)
    assert "2 failed" in result.summary
    assert "assert -1 == 3" in result.first_failure
    assert "== 10" not in result.first_failure and "short test summary" not in result.first_failure


def test_first_failure_for_code_that_does_not_load(course, tmp_path):
    (tmp_path / "calc.py").write_text("def add(a, b)\n")
    result = check(course.exercise(f"{LESSON}/build-add"), tmp_path)
    assert "SyntaxError" in result.first_failure
    assert result.details == []


def test_review_names_stray_and_vague_findings_without_hinting(course, tmp_path):
    answer = (
        '[[finding]]\nfile = "calc.py"\nline = 2\nwhy = "bad"\n'
        '[[finding]]\nfile = "calc.py"\nline = 5\nwhy = "looks like a bug to me"\n'
        '[[finding]]\nfile = "other.py"\nline = 9\nwhy = "also suspicious here"\n'
    )
    (tmp_path / "answer.toml").write_text(answer)
    result = check(course.exercise(f"{LESSON}/review-add"), tmp_path)
    assert not result.passed
    assert any("calc.py:2" in line and "don't say why" in line for line in result.details)
    assert any(
        "calc.py:5" in line and "other.py:9" in line and "don't match" in line
        for line in result.details
    )
    assert not any(line.startswith("Found:") for line in result.details)


def test_first_failure_drops_earlier_chained_exceptions(course, tmp_path):
    ex = course.exercise(f"{LESSON}/debug-add")
    shutil.copytree(ex.path, tmp_path / "ex")
    tests = tmp_path / "ex" / "tests" / "test_calc.py"
    tests.write_text(
        "def inner():\n"
        '    raise KeyError("missing_key")\n\n'
        "def test_direct_cause():\n"
        "    try:\n"
        "        inner()\n"
        "    except KeyError as e:\n"
        '        raise RuntimeError("outer failure") from e\n'
    )
    chained = type(ex)(ex.id, ex.kind, ex.title, ex.minutes, tmp_path / "ex", ex.hints)
    result = check(chained, chained.starter)
    assert "outer failure" in result.first_failure
    assert "missing_key" not in result.first_failure
    assert "direct cause" not in result.first_failure
    assert "missing_key" in result.output
    assert "direct cause" in result.output

    tests.write_text(
        "def test_during_handling():\n"
        "    try:\n"
        "        1 / 0\n"
        "    except ZeroDivisionError:\n"
        '        raise ValueError("final error")\n'
    )
    during = check(chained, chained.starter)
    assert "final error" in during.first_failure
    assert "ZeroDivisionError" not in during.first_failure
    assert "During handling" not in during.first_failure
    assert "ZeroDivisionError" in during.output


def test_other_failures_details_for_one_and_many_failures(course, tmp_path):
    ex = course.exercise(f"{LESSON}/debug-add")
    shutil.copytree(ex.path, tmp_path / "ex")
    tests = tmp_path / "ex" / "tests" / "test_calc.py"
    single = type(ex)(ex.id, ex.kind, ex.title, ex.minutes, tmp_path / "ex", ex.hints)
    assert check(single, single.starter).details == []

    body = [
        "def test_first_problem():\n    assert False",
        "def test_a_400_raises_at_once():\n    assert False",
        *[f"def test_case_{i}():\n    assert False" for i in range(2, 11)],
    ]
    tests.write_text("\n\n".join(body) + "\n")
    many = check(single, single.starter)
    assert many.details[0] == "Also failing: a 400 raises at once"
    assert len(many.details) == 9
    assert many.details[-1] == "and 2 more failing"
