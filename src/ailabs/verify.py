"""The gate: prove that content is well formed and every exercise really works."""

import json
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ailabs.checks import check
from ailabs.course import (
    EXERCISE_MARK,
    SCENE_MARK,
    ContentError,
    Course,
    Exercise,
    Lesson,
    load_course,
)
from ailabs.scenes import icon_problems, load_scene, scene_problems

MIN_QUIZ = 3
MIN_VISUALS = 3
MAX_WARMUP_MINUTES = 10
TERMS = (3, 7)
THEORY_WORDS = (500, 2200)
RUN_BLOCK = re.compile(r"^```python run[ \t]*\n(.*?)^```[ \t]*$", re.M | re.S)
RUN_TIMEOUT = 10


def verify_lesson(lesson: Lesson) -> list[str]:
    """Problems with a lesson's own files. Exercises are verified separately."""
    problems = []
    if len(lesson.quiz) < MIN_QUIZ:
        problems.append(f"needs at least {MIN_QUIZ} quiz questions")
    if len({q.id for q in lesson.quiz}) != len(lesson.quiz):
        problems.append("quiz question ids must be unique")
    for q in lesson.quiz:
        if not 0 <= q.answer < len(q.options):
            problems.append(f"{q.id}: answer is not an option")
    if not lesson.objectives:
        problems.append("needs objectives")
    if not TERMS[0] <= len(lesson.terms) <= TERMS[1]:
        problems.append(f"needs {TERMS[0]} to {TERMS[1]} [[term]] entries")
    if not lesson.exercises:
        problems.append("needs exercises")
    else:
        first = lesson.exercises[0]
        if first.kind not in ("build", "debug") or first.minutes > MAX_WARMUP_MINUTES:
            problems.append(f"the first exercise must be a {MAX_WARMUP_MINUTES} minute warm-up")
    if not (lesson.path / "theory.md").is_file():
        return [f"{lesson.id}: {p}" for p in [*problems, "theory.md is missing"]]
    words = len(lesson.theory.split())
    if not THEORY_WORDS[0] <= words <= THEORY_WORDS[1]:
        problems.append(f"theory.md has {words} words, expected {THEORY_WORDS}")
    if '<details class="predict">' not in lesson.theory:
        problems.append("theory.md needs a predict block")
    if "## Where it breaks" not in lesson.theory:
        problems.append("theory.md needs a '## Where it breaks' section")
    placed = sorted(EXERCISE_MARK.findall(lesson.theory))
    if placed != sorted(ex.id.split("/")[-1] for ex in lesson.exercises):
        problems.append(f"theory.md must place every exercise exactly once, found {placed}")
    scenes = SCENE_MARK.findall(lesson.theory)
    if len(scenes) < MIN_VISUALS:
        problems.append(f"theory.md needs at least {MIN_VISUALS} [[scene: name]] visuals")
    animated = 0
    briefs = [ex.path / "brief.md" for ex in lesson.exercises]
    scenes += [n for b in briefs if b.is_file() for n in SCENE_MARK.findall(b.read_text())]
    for name in scenes:
        try:
            scene = load_scene(lesson.path, name)
            animated += "steps" in scene
            found = scene_problems(scene) or icon_problems(scene, lesson.path)
        except (OSError, json.JSONDecodeError) as e:
            found = [str(e)]
        problems += [f"scene {name}: {p}" for p in found]
    if not animated:
        problems.append("needs at least one scene with steps")
    return [f"{lesson.id}: {p}" for p in problems]


def verify_run_blocks(lesson: Lesson) -> list[str]:
    """Every ```python run block must run cleanly on its own, as a reader would run it."""
    if not (lesson.path / "theory.md").is_file():
        return []
    problems = []
    for n, code in enumerate(RUN_BLOCK.findall(lesson.theory), 1):
        with tempfile.TemporaryDirectory(prefix="ailabs-run-") as tmp:
            (Path(tmp) / "block.py").write_text(code)
            try:
                run = subprocess.run(
                    [sys.executable, "block.py"],
                    cwd=tmp,
                    capture_output=True,
                    text=True,
                    timeout=RUN_TIMEOUT,
                )
            except subprocess.TimeoutExpired:
                problems.append(
                    f"{lesson.id}: python run block {n} runs longer than {RUN_TIMEOUT} seconds"
                )
                continue
        if run.returncode:
            error = "\n".join(run.stderr.strip().splitlines()[-5:])
            problems.append(f"{lesson.id}: python run block {n} fails:\n{error}")
    return problems


def verify_path(course: Course) -> list[str]:
    """Nobody may be asked to know something the path has not taught yet."""
    ids = [lesson.id for lesson in course.path]
    placed = {lesson.id for stage in course.stages for lesson in stage.lessons}
    problems = [f"{i}: not placed in path.toml" for i in ids if i not in placed]
    for n, lesson in enumerate(course.path):
        late = [need for need in lesson.needs if need in ids[n:]]
        problems += [f"{lesson.id}: needs {need}, which comes later" for need in late]
        unknown = [need for need in lesson.needs if need not in ids]
        problems += [f"{lesson.id}: needs {need}, which does not exist" for need in unknown]
    return problems


def verify_exercise(exercise: Exercise) -> list[str]:
    needed = {"review": "flaws.toml", "design": "rubric.toml"}.get(exercise.kind, "tests")
    missing = [n for n in ("brief.md", "starter", "solution", needed) if not _exists(exercise, n)]
    if missing:
        return [f"{exercise.id}: missing {', '.join(missing)}"]
    problems = []
    if exercise.kind in ("build", "debug") and len(exercise.hints) != 3:
        problems.append("needs exactly 3 hints")
    if exercise.kind == "review":
        problems += _flaw_problems(exercise)
    if not problems:
        with tempfile.TemporaryDirectory(prefix="ailabs-gate-") as tmp:
            work = Path(tmp) / "work"
            shutil.copytree(exercise.starter, work)
            before = check(exercise, work)
            if before.passed:
                problems.append("the untouched starter already passes")
            elif "error" in before.summary.lower() and "failed" not in before.summary.lower():
                problems.append(f"the starter crashes instead of failing tests: {before.summary}")
            shutil.copytree(exercise.solution, work, dirs_exist_ok=True)
            after = check(exercise, work)
            if not after.passed:
                problems.append(f"the solution fails: {after.summary}\n{after.output}")
    return [f"{exercise.id}: {p}" for p in problems]


def _exists(exercise: Exercise, name: str) -> bool:
    return (exercise.path / name).exists()


def _flaw_problems(exercise: Exercise) -> list[str]:
    problems = []
    for flaw in tomllib.loads((exercise.path / "flaws.toml").read_text()).get("flaw", []):
        file = exercise.starter / flaw["file"]
        if not file.is_file():
            problems.append(f"flaw file {flaw['file']} is not in starter/")
        elif not 1 <= flaw["start"] <= flaw["end"] <= len(file.read_text().splitlines()):
            problems.append(f"flaw {flaw['title']!r} has lines outside {flaw['file']}")
    return problems


def main(argv: list[str] | None = None) -> int:
    wanted = sys.argv[1:] if argv is None else argv
    try:
        course = load_course()
        lessons = [course.lesson(i) for i in wanted] if wanted else course.lessons
    except ContentError as e:
        print(e)
        return 1
    except KeyError as e:
        print(f"No lesson {e}. Known: {', '.join(x.id for x in course.lessons) or 'none'}")
        return 1
    exercises = [ex for lesson in lessons for ex in lesson.exercises]
    problems = verify_path(course) + [p for lesson in lessons for p in verify_lesson(lesson)]
    problems += [p for lesson in lessons for p in verify_run_blocks(lesson)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for found in pool.map(verify_exercise, exercises):
            problems += found
    for problem in problems:
        print(f"FAIL {problem}")
    print(f"{len(lessons)} lessons, {len(exercises)} exercises, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
