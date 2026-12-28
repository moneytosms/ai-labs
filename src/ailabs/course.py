"""Load course content from disk. See "Content format" in Spec.md."""

import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

KINDS = ("build", "debug", "review", "design")
# A line like "[[exercise: build-chat]]" in theory.md places that exercise in the text.
EXERCISE_MARK = re.compile(r"^\[\[exercise: ([a-z0-9-]+)\]\]$", re.MULTILINE)
# "[[scene: agent-loop]]" plays assets/agent-loop.scene.json at that point.
SCENE_MARK = re.compile(r"^\[\[scene: ([a-z0-9-]+)\]\]$", re.MULTILINE)


class ContentError(Exception):
    """Course content is malformed. The message names the file."""


@dataclass(frozen=True)
class Question:
    id: str  # "<lesson id>#<question id>"
    prompt: str
    options: list[str]
    answer: int
    why: str


@dataclass(frozen=True)
class Term:
    name: str
    meaning: str


@dataclass(frozen=True)
class Exercise:
    id: str  # "<track>/<lesson>/<exercise>"
    kind: str
    title: str
    minutes: int
    path: Path
    hints: list[str] = field(default_factory=list)

    @property
    def brief(self) -> str:
        return (self.path / "brief.md").read_text()

    @property
    def starter(self) -> Path:
        return self.path / "starter"

    @property
    def solution(self) -> Path:
        return self.path / "solution"


@dataclass(frozen=True)
class Lesson:
    id: str  # "<track>/<lesson>"
    title: str
    summary: str
    minutes: int
    path: Path
    objectives: list[str]
    sources: list[str]
    quiz: list[Question]
    exercises: list[Exercise]
    needs: list[str] = field(default_factory=list)  # lesson ids to do first
    terms: list[Term] = field(default_factory=list)  # words to explain before the theory

    @property
    def theory(self) -> str:
        return (self.path / "theory.md").read_text()


@dataclass(frozen=True)
class Track:
    id: str
    title: str
    summary: str
    order: int
    lessons: list[Lesson]


@dataclass(frozen=True)
class Stage:
    """One step of the suggested path. Its lessons can come from any track."""

    title: str
    summary: str
    lessons: list[Lesson]


@dataclass(frozen=True)
class Course:
    tracks: list[Track]
    stages: list[Stage] = field(default_factory=list)

    @property
    def path(self) -> list[Lesson]:
        """Every lesson in the order a beginner should take them."""
        placed = [lesson for stage in self.stages for lesson in stage.lessons]
        return placed + [lesson for lesson in self.lessons if lesson not in placed]

    @property
    def lessons(self) -> list[Lesson]:
        return [lesson for track in self.tracks for lesson in track.lessons]

    @property
    def exercises(self) -> list[Exercise]:
        return [ex for lesson in self.lessons for ex in lesson.exercises]

    def lesson(self, lesson_id: str) -> Lesson:
        """Raises KeyError if unknown."""
        return {lesson.id: lesson for lesson in self.lessons}[lesson_id]

    def exercise(self, exercise_id: str) -> Exercise:
        """Raises KeyError if unknown."""
        return {ex.id: ex for ex in self.exercises}[exercise_id]

    def question(self, question_id: str) -> Question:
        """Raises KeyError if unknown."""
        return {q.id: q for lesson in self.lessons for q in lesson.quiz}[question_id]


def content_root() -> Path:
    """Installed wheels carry content inside the package; a checkout has it at the repo root."""
    packaged = Path(__file__).parent / "content"
    return packaged if packaged.is_dir() else Path(__file__).parents[2] / "content"


def load_course(root: Path | None = None) -> Course:
    root = root or content_root()
    tracks = [_load_track(f.parent) for f in sorted(root.glob("*/track.toml"))]
    course = Course(sorted(tracks, key=lambda t: t.order))
    file = root / "path.toml"
    if not file.is_file():
        return course
    known = {lesson.id: lesson for lesson in course.lessons}
    try:
        stages = [
            Stage(s["title"], s["summary"], [known[i] for i in s["lessons"] if i in known])
            for s in _read(file)["stage"]
        ]
    except KeyError as e:
        raise ContentError(f"{file}: missing {e}") from e
    return Course(course.tracks, stages)


def _load_track(path: Path) -> Track:
    data = _read(path / "track.toml")
    lessons = [_load_lesson(f.parent) for f in sorted(path.glob("*/lesson.toml"))]
    try:
        return Track(path.name, data["title"], data["summary"], data["order"], lessons)
    except KeyError as e:
        raise ContentError(f"{path / 'track.toml'}: missing {e}") from e


def _load_lesson(path: Path) -> Lesson:
    file = path / "lesson.toml"
    data = _read(file)
    lesson_id = f"{path.parent.name}/{path.name}"
    try:
        quiz = [
            Question(f"{lesson_id}#{q['id']}", q["prompt"], q["options"], q["answer"], q["why"])
            for q in data.get("quiz", [])
        ]
        exercises = [
            Exercise(
                id=f"{lesson_id}/{e['slug']}",
                kind=e["kind"],
                title=e["title"],
                minutes=e["minutes"],
                path=path / "exercises" / e["slug"],
                hints=e.get("hints", []),
            )
            for e in data.get("exercise", [])
        ]
        lesson = Lesson(
            id=lesson_id,
            title=data["title"],
            summary=data["summary"],
            minutes=data["minutes"],
            path=path,
            objectives=data["objectives"],
            sources=data.get("sources", []),
            quiz=quiz,
            exercises=exercises,
            needs=data.get("needs", []),
            terms=[Term(t["name"], t["meaning"]) for t in data.get("term", [])],
        )
    except KeyError as e:
        raise ContentError(f"{file}: missing {e}") from e
    for ex in exercises:
        if ex.kind not in KINDS:
            raise ContentError(f"{file}: {ex.id} has unknown kind {ex.kind!r}")
    return lesson


def _read(file: Path) -> dict:
    try:
        return tomllib.loads(file.read_text())
    except tomllib.TOMLDecodeError as e:
        raise ContentError(f"{file}: {e}") from e
