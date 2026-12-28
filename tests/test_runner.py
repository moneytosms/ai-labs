import dataclasses
from pathlib import Path

from ailabs import verify
from ailabs.course import load_course
from ailabs.web.server import render_markdown

FIXTURE = Path(__file__).parent / "fixtures" / "course"
LESSON = "demo/01-adding"


def test_python_run_fence_becomes_an_editor():
    html = str(render_markdown("```python run\nprint(1)\n```"))
    assert '<div class="runner" data-runner>' in html
    assert '<textarea aria-label="Python code" spellcheck="false">print(1)</textarea>' in html
    assert '<button type="button" data-run>Run</button>' in html
    assert '<button type="button" data-reset>Reset</button>' in html
    assert '<pre class="runner-out" role="status" hidden></pre>' in html


def test_runner_code_is_escaped():
    html = str(render_markdown("```python run\nif a < b: print('</textarea>')\n```"))
    assert "a &lt; b" in html
    assert "</textarea>')" not in html


def test_plain_python_fence_is_unchanged():
    html = str(render_markdown("```python\nprint(1)\n```"))
    assert "data-runner" not in html
    assert "<textarea" not in html


def _lesson_with_theory(tmp_path, theory):
    lesson = load_course(FIXTURE).lesson(LESSON)
    (tmp_path / "theory.md").write_text(theory)
    return dataclasses.replace(lesson, path=tmp_path)


def test_run_blocks_that_run_cleanly_pass_the_gate(tmp_path):
    lesson = _lesson_with_theory(tmp_path, "```python run\nprint(2 + 3)\n```\n")
    assert verify.verify_run_blocks(lesson) == []


def test_a_failing_run_block_names_the_lesson_and_shows_the_error(tmp_path):
    lesson = _lesson_with_theory(tmp_path, "Intro\n\n```python run\nprint(1 / 0)\n```\n")
    problems = verify.verify_run_blocks(lesson)
    assert len(problems) == 1
    assert problems[0].startswith(f"{LESSON}: python run block 1 fails")
    assert "ZeroDivisionError" in problems[0]


def test_a_run_block_that_hangs_fails_the_gate(tmp_path, monkeypatch):
    monkeypatch.setattr(verify, "RUN_TIMEOUT", 0.5)
    lesson = _lesson_with_theory(tmp_path, "```python run\nwhile True:\n    pass\n```\n")
    problems = verify.verify_run_blocks(lesson)
    assert problems == [f"{LESSON}: python run block 1 runs longer than 0.5 seconds"]


def test_plain_python_is_not_run_by_the_gate(tmp_path):
    lesson = _lesson_with_theory(tmp_path, "```python\nraise SystemExit(1)\n```\n")
    assert verify.verify_run_blocks(lesson) == []
