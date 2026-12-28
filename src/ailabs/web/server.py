"""The web app. See "Web app" in Spec.md."""

import hashlib
import json
import os
import re
import shlex
import shutil
import signal
import socket
import subprocess
import textwrap
import threading
import tomllib
import webbrowser
from datetime import UTC, date, datetime
from math import atan2, cos, sin
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from markdown_it import MarkdownIt
from markupsafe import Markup, escape
from pydantic import BaseModel
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import TextLexer, get_lexer_by_name, get_lexer_for_filename
from pygments.util import ClassNotFound

from ailabs import checks, config, progress, sync
from ailabs.course import EXERCISE_MARK, SCENE_MARK, Course, Exercise, Lesson, Stage
from ailabs.scenes import icon_file, load_scene, read_icon, resolve_scene
from ailabs.workspace import Workspace, WorkspaceError, files_lock

HERE = Path(__file__).parent
ALLOWED_HOST = re.compile(r"(127\.0\.0\.1|localhost)(:\d+)?", re.IGNORECASE)
CSP = "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'"
GRAPHICAL_EDITORS = {"code", "code-insiders", "codium", "cursor", "zed", "zeditor", "windsurf"}
GRAPHICAL_EDITORS |= {"subl", "mate", "gedit", "kate", "gvim", "mvim", "idea", "pycharm"}
SCENE_FILE = re.compile(r"([a-z0-9-]+)\.scene\.json")
ANSWER_FILES = {"answer.toml", "grades.toml"}
# One sketch color per stage, repeating. Green and red are kept for pass and fail.
STAGE_COLORS = ("blue", "orange", "teal", "ink")
ROW = 4  # stops in one row of the wide map


class Setup(BaseModel):
    source: str = ""  # URL or path of an existing repo; empty starts fresh
    path: str = ""  # folder for a new or cloned workspace


class Ref(BaseModel):
    id: str


class Answer(BaseModel):
    id: str
    answer: int


class Finding(BaseModel):
    file: str
    line: int
    why: str


class Findings(BaseModel):
    id: str
    version: str
    findings: list[Finding]


class Design(BaseModel):
    id: str
    version: str
    text: str


class Grade(BaseModel):
    id: str
    criterion: str
    grade: str


class NeedsSetup(Exception):
    pass


def _highlight(code: str, lang: str, _attrs: str = "") -> str:
    try:
        lexer = get_lexer_by_name(lang) if lang else TextLexer()
    except ClassNotFound:
        lexer = TextLexer()
    return highlight(code, lexer, HtmlFormatter(nowrap=True))


MARKDOWN = MarkdownIt("commonmark", {"html": True, "highlight": _highlight}).enable("table")


def render_markdown(text: str) -> Markup:
    """Course markdown to HTML. Course content is trusted; learner text never goes through here."""
    return Markup(MARKDOWN.render(text))


def find_editor() -> list[str] | None:
    """$VISUAL or $EDITOR if graphical, else the first of code, cursor, zed on PATH."""
    for name in ("VISUAL", "EDITOR"):
        command = shlex.split(os.environ.get(name, ""))
        if command and Path(command[0]).name in GRAPHICAL_EDITORS and shutil.which(command[0]):
            return command
    return next(([found] for e in ("code", "cursor", "zed") if (found := shutil.which(e))), None)


def start_saving(app: FastAPI) -> None:
    """Pull and start Autosave for the configured workspace, if there is one."""
    root = config.load_settings().workspace
    if root is None:
        return
    try:
        ws = Workspace.open(root)
    except WorkspaceError:
        return
    if app.state.autosave:
        _note_sync(app, app.state.autosave.stop())
    _note_sync(app, sync.pull(ws))
    app.state.autosave = sync.Autosave(ws)
    app.state.autosave.start()


def _note_sync(app: FastAPI, result: sync.SyncResult) -> None:
    app.state.sync_problem = "" if result.ok else result.message


def _workspace() -> Workspace:
    root = config.load_settings().workspace
    if root is None:
        raise NeedsSetup
    try:
        return Workspace.open(root)
    except WorkspaceError as error:
        raise NeedsSetup from error


def _version(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def _read(file: Path) -> str:
    return file.read_text(errors="replace") if file.is_file() else ""


def _files_version(folder: Path) -> str:
    """Changes whenever a learner file is added, removed or written."""
    stamps = []
    for root, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in ("__pycache__", ".git", ".pytest_cache")]
        for name in files:
            try:
                stat = os.stat(os.path.join(root, name))
            except OSError:
                continue  # removed while we looked
            stamps.append(f"{root}/{name}:{stat.st_mtime_ns}:{stat.st_size}")
    return _version("\n".join(sorted(stamps)))


def _toml_string(text: str) -> str:
    return json.dumps(text, ensure_ascii=False).replace("\x7f", "\\u007f")


def _load_toml(file: Path) -> dict:
    """A learner's TOML file. Refuses a broken one so that saving never wipes hand edits."""
    try:
        return tomllib.loads(_read(file))
    except tomllib.TOMLDecodeError as error:
        raise HTTPException(
            409, f"{file.name} is not valid TOML. Fix it in your editor, then try again. {error}"
        ) from error


def _review_files(exercise: Exercise, folder: Path) -> list[dict]:
    """The learner's copy of each starter file, highlighted line by line."""
    files = []
    for source in sorted(exercise.starter.rglob("*")):
        name = source.relative_to(exercise.starter).as_posix()
        if not source.is_file() or name in ANSWER_FILES or "__pycache__" in name:
            continue
        file = folder / name
        if not file.resolve().is_relative_to(folder.resolve()) or not file.is_file():
            continue
        code = _read(file)
        try:
            lexer = get_lexer_for_filename(name, stripnl=False)
        except ClassNotFound:
            lexer = TextLexer(stripnl=False)
        lines = highlight(code, lexer, HtmlFormatter(nowrap=True)).split("\n")
        files.append({"name": name, "lines": [Markup(x) for x in lines[: len(code.splitlines())]]})
    return files


def _findings_state(folder: Path) -> dict:
    file = folder / "answer.toml"
    try:
        findings = tomllib.loads(_read(file)).get("finding", [])
        error = ""
    except tomllib.TOMLDecodeError as e:
        findings, error = [], f"answer.toml is not valid TOML: {e}"
    if not isinstance(findings, list):
        findings, error = [], "answer.toml: write each finding under a [[finding]] heading"
    clean = [
        {"file": str(f.get("file", "")), "line": f.get("line"), "why": str(f.get("why", ""))}
        for f in findings
        if isinstance(f, dict) and isinstance(f.get("line"), int)
    ]
    return {"findings": clean, "version": _version(_read(file)), "error": error}


def _design_state(exercise: Exercise, folder: Path) -> dict:
    """The design and, only once it is long enough, the criteria and the model answer."""
    rubric = tomllib.loads((exercise.path / "rubric.toml").read_text())
    text = _read(folder / "design.md")
    words = checks.design_words(folder)
    state = {
        "text": text,
        "version": _version(text),
        "words": words,
        "min_words": rubric["min_words"],
        "criteria": [],
        "model": "",
        "error": "",
    }
    if words < rubric["min_words"]:
        return state
    try:
        grades = tomllib.loads(_read(folder / "grades.toml")).get("grades", {})
    except tomllib.TOMLDecodeError as e:
        grades, state["error"] = {}, f"grades.toml is not valid TOML: {e}"
    if not isinstance(grades, dict):
        grades = {}
    state["criteria"] = [
        {
            "id": c["id"],
            "text": c["text"],
            "look_for": c["look_for"],
            "grade": grades.get(c["id"], ""),
        }
        for c in rubric["criterion"]
    ]
    state["model"] = str(render_markdown(_read(exercise.solution / "design.md")))
    return state


def _stages(course: Course) -> list[Stage]:
    """The path's stages that have lessons. Lessons path.toml doesn't place still show up."""
    stages = [stage for stage in course.stages if stage.lessons]
    placed = {lesson.id for stage in stages for lesson in stage.lessons}
    rest = [lesson for lesson in course.path if lesson.id not in placed]
    if rest:
        stages.append(Stage("More lessons" if stages else "Lessons", "", rest))
    return stages


def _lesson_line(course: Course, lesson: Lesson, events: list[dict], current: str = "") -> dict:
    """The flow down the side of a lesson or exercise page: exercises as nodes."""
    track = next(t for t in course.tracks if lesson in t.lessons)
    index, stage = next((i, s) for i, s in enumerate(_stages(course)) if lesson in s.lessons)
    passed = progress.passed_ids(events)
    opened = {e["id"] for e in events}
    stops = [
        {
            "id": ex.id,
            "slug": ex.id.rsplit("/", 1)[1],
            "title": ex.title,
            "kind": ex.kind,
            "minutes": ex.minutes,
            "warmup": n == 0,
            "state": "Passed"
            if ex.id in passed
            else "In progress"
            if ex.id in opened
            else "Not started",
            "current": ex.id == current,
        }
        for n, ex in enumerate(lesson.exercises)
    ]
    color = STAGE_COLORS[index % len(STAGE_COLORS)]
    return {"color": color, "stage": stage.title, "track": track.title, "stops": stops}


def _arrow(x1: float, y1: float, x2: float, y2: float, bend: float) -> str:
    """A hand-drawn arrow as SVG path data: two strokes that don't quite agree, then the head."""
    length = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5 or 1
    cx = (x1 + x2) / 2 + bend * (y2 - y1) / length
    cy = (y1 + y2) / 2 - bend * (x2 - x1) / length
    angle = atan2(y2 - cy, x2 - cx)
    left, right = (
        f"M{x2 - 13 * cos(angle + turn):.1f} {y2 - 13 * sin(angle + turn):.1f}L{x2:.1f} {y2:.1f}"
        for turn in (0.5, -0.45)
    )
    return (
        f"M{x1:.1f} {y1:.1f}Q{cx:.1f} {cy:.1f} {x2:.1f} {y2:.1f}"
        f"M{x1 + 1:.1f} {y1 + 2:.1f}Q{cx - 3:.1f} {cy + 3:.1f} {x2:.1f} {y2:.1f}"
        f"{left}{right}"
    )


def _art(lesson: Lesson, used: set[str]) -> list[dict]:
    """The illustration for a lesson's stop: the first one from its scenes that is still unused."""
    names = []
    for scene in SCENE_MARK.findall(lesson.theory):
        try:
            nodes = load_scene(lesson.path, scene)["nodes"]
            names += [n["icon"] for n in nodes if n["shape"] == "icon"]
        except (OSError, ValueError, KeyError, TypeError):
            continue
    for name in [*(n for n in names if n not in used), *names, "flag"]:
        try:
            paths = read_icon(icon_file(lesson.path, name))
        except (OSError, ValueError, KeyError):
            continue
        used.add(name)
        return paths
    return []


def _stop(course: Course, lesson: Lesson, number: int, events: list[dict], wrap: int) -> dict:
    return {
        "id": lesson.id,
        "number": number,
        "title": lesson.title,
        "label": textwrap.wrap(f"{number}. {lesson.title}", wrap),
        "track": next(t.title for t in course.tracks if lesson in t.lessons),
        "done": progress.lesson_done(lesson, events),
        "exercises": [ex.id for ex in lesson.exercises],
        "seed": int(_version(lesson.id)[:6], 16) + 1,
    }


def _stage(index: int, stage: Stage, wrap_title: int, wrap_summary: int) -> dict:
    return {
        "number": index + 1,
        "color": STAGE_COLORS[index % len(STAGE_COLORS)],
        "title": textwrap.wrap(stage.title, wrap_title),
        "summary": textwrap.wrap(stage.summary, wrap_summary),
        "stops": [],
        "arrows": [],
    }


def _next_step(course: Course, lesson: Lesson, exercise: Exercise) -> dict | None:
    """What comes right after an exercise: next exercise, quiz, or next lesson on the path."""
    exercises = lesson.exercises
    index = exercises.index(exercise)
    if index + 1 < len(exercises):
        nxt = exercises[index + 1]
        return {"url": f"/exercise/{nxt.id}", "title": nxt.title}
    if lesson.quiz:
        return {"url": f"/lesson/{lesson.id}#quiz", "title": "Quiz"}
    nxt = _next_lesson(course, lesson)
    return {"url": f"/lesson/{nxt.id}", "title": nxt.title} if nxt else None


def _next_lesson(course: Course, lesson: Lesson) -> Lesson | None:
    after = course.path[course.path.index(lesson) + 1 :]
    return after[0] if after else None


def _prev_lesson(course: Course, lesson: Lesson) -> Lesson | None:
    index = course.path.index(lesson)
    return course.path[index - 1] if index else None


def _prev_step(lesson: Lesson, exercise: Exercise) -> dict:
    """What came right before an exercise: the one before it, or the lesson itself."""
    index = lesson.exercises.index(exercise)
    if not index:
        return {"url": f"/lesson/{lesson.id}", "title": lesson.title}
    before = lesson.exercises[index - 1]
    return {"url": f"/exercise/{before.id}", "title": before.title}


def _wide_board(course: Course, events: list[dict], art: dict) -> dict:
    """One band per stage, stops left to right, and the trail swinging back to the next band."""
    stages, top, number, last = [], 0, 0, None
    for index, stage in enumerate(_stages(course)):
        band = _stage(index, stage, 17, 28)
        for n, lesson in enumerate(stage.lessons):
            number += 1
            stop = _stop(course, lesson, number, events, 21)
            row, column = divmod(n, ROW)
            stop |= {"x": 370 + column * 216, "y": top + 134 + row * 250 + (column % 2) * 22}
            stop |= {"tx": stop["x"], "ty": stop["y"] + 72, "art": art[lesson.id]}
            stop["row_start"] = bool(last and column == 0)
            if last:
                x, y, x2, y2 = last["x"], last["y"], stop["x"], stop["y"]
                if column:
                    trail = _arrow(x + 58, y, x2 - 60, y2, 16 if n % 2 else -16)
                else:  # out to the right margin, back along the gap, down into the next row
                    gap = y2 - 110
                    trail = (
                        f"M{x + 58} {y}C1150 {y} 1150 {gap} {x} {gap}L{x2 + 40} {gap}"
                        f"Q{x2} {gap} {x2} {y2 - 58}m-7 -13l7 13l7 -13"
                    )
                band["arrows"].append(trail)
            band["stops"].append(stop)
            last = stop
        band |= {"x": 0, "y": top + 112}
        stages.append(band)
        top += 46 + 250 * -(-len(stage.lessons) // ROW)
    return {"width": 1120, "height": top + 20, "stages": stages}


def _narrow_board(course: Course, events: list[dict], art: dict) -> dict:
    """The same trail running down the left edge, with the words beside it."""
    stages, y, number, last = [], 0, 0, None
    for index, stage in enumerate(_stages(course)):
        band = _stage(index, stage, 20, 30)
        band |= {"x": 116, "y": y + 34}
        y += 58 + 26 * len(band["title"]) + 20 * len(band["summary"])
        for lesson in stage.lessons:
            number += 1
            stop = _stop(course, lesson, number, events, 24)
            y += 62
            stop |= {"x": 52, "y": y, "tx": 116, "art": art[lesson.id]}
            stop["ty"] = y - 11 * len(stop["label"])
            if last:
                band["arrows"].append(_arrow(52, last["y"] + 52, 52, y - 54, 0))
            band["stops"].append(stop)
            last = stop
            y += 62
        stages.append(band)
    return {"width": 360, "height": y + 20, "stages": stages}


def _map(course: Course, events: list[dict]) -> dict:
    """The home board, laid out twice from course data: wide and narrow screens."""
    lessons = course.path
    suggested = progress.next_exercise(course, events)
    used: set[str] = set()
    art = {lesson.id: _art(lesson, used) for lesson in lessons}
    boards = (
        {
            "wide": _wide_board(course, events, art),
            "narrow": _narrow_board(course, events, art),
        }
        if lessons
        else {}
    )
    return {
        "boards": boards,
        "next": suggested,
        "here": suggested.id.rsplit("/", 1)[0] if suggested else "",
        "new": not events,
        "lessons": len(lessons),
        "stages": len(_stages(course)),
        "hours": round(sum(lesson.minutes for lesson in lessons) / 60),
        "done": sum(progress.lesson_done(lesson, events) for lesson in lessons),
    }


def _scene(lesson: Lesson, name: str) -> str:
    """Where the player mounts a scene. The captions are the fallback without JavaScript."""
    try:
        scene = load_scene(lesson.path, name)
        if "steps" in scene:
            items = "".join(f"<li>{escape(step['say'])}</li>" for step in scene["steps"])
            fallback = f"<ol>{items}</ol>"
        else:
            fallback = f"<p>{escape(scene['caption'])}</p>"
    except (OSError, ValueError, KeyError, TypeError):
        return "<p>This diagram could not be loaded.</p>"
    url = f"/lesson/{lesson.id}/assets/{name}.scene.json"
    return f'<div class="scene" data-scene="{url}">{fallback}</div>'


def _render_course_text(lesson: Lesson, text: str, cards: dict[str, str] | None = None) -> Markup:
    """Theory or a brief, with scenes and exercise cards where their marks are."""
    marked = EXERCISE_MARK.sub(lambda m: f"<!--exercise:{m[1]}-->", text)
    marked = SCENE_MARK.sub(lambda m: f"<!--scene:{m[1]}-->", marked)
    html = re.sub(
        r"<!--(exercise|scene):([a-z0-9-]+)-->",
        lambda m: (cards or {}).get(m[2], "") if m[1] == "exercise" else _scene(lesson, m[2]),
        str(render_markdown(marked)),
    )
    assets = rf"\1=\2/lesson/{lesson.id}/assets/"
    return Markup(re.sub(r"""(src|href)=(["'])(?:\./)?assets/""", assets, html))


def create_app(course: Course) -> FastAPI:
    """Build the app. Settings and the workspace are read per request, so setup needs no restart."""
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.state.autosaving = False  # set by serve()
    app.state.autosave = None
    app.state.sync_problem = ""
    templates = Jinja2Templates(HERE / "templates")
    templates.env.filters["markdown"] = render_markdown
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")

    # Routes that touch files, git or checks are plain `def`, so they run outside the event loop.

    @app.middleware("http")
    async def guard(request: Request, call_next):
        if not ALLOWED_HOST.fullmatch(request.headers.get("host", "")):
            return JSONResponse({"message": "Use http://127.0.0.1 or localhost."}, 400)
        if request.method not in ("GET", "HEAD") and request.headers.get("x-lab") != "1":
            return JSONResponse({"message": "Missing X-Lab header."}, 403)
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = CSP
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(NeedsSetup)
    def needs_setup(request: Request, _error: NeedsSetup):
        if request.url.path.startswith("/api/"):
            return JSONResponse({"message": "Set up a workspace first: open /setup."}, 409)
        return RedirectResponse("/setup", 303)

    @app.exception_handler(WorkspaceError)
    def workspace_error(_request: Request, error: WorkspaceError):
        return JSONResponse({"message": str(error)}, 409)

    @app.exception_handler(OSError)
    def file_error(_request: Request, error: OSError):
        return JSONResponse({"message": f"Could not use a file: {error}"}, 409)

    @app.exception_handler(HTTPException)
    def http_error(_request: Request, error: HTTPException):
        return JSONResponse({"message": error.detail}, error.status_code)

    def page(request: Request, name: str, **context) -> HTMLResponse:
        context["sync_problem"] = app.state.sync_problem
        return templates.TemplateResponse(request, name, context)

    def find_lesson(lesson_id: str) -> Lesson:
        try:
            return course.lesson(lesson_id)
        except KeyError:
            raise HTTPException(404, "No such lesson.") from None

    def find_exercise(exercise_id: str, *kinds: str) -> Exercise:
        try:
            exercise = course.exercise(exercise_id)
        except KeyError:
            raise HTTPException(404, "No such exercise.") from None
        if kinds and exercise.kind not in kinds:
            raise HTTPException(404, f"Not a {kinds[0]} exercise.")
        return exercise

    def opened(exercise: Exercise) -> Path:
        folder = _workspace().exercise_dir(exercise)
        if not folder.is_dir():
            raise HTTPException(409, "Open the exercise first.")
        return folder

    @app.get("/setup")
    def setup_page(request: Request):
        root, problem = config.load_settings().workspace, ""
        if root:
            try:
                Workspace.open(root)
            except WorkspaceError as error:
                problem = str(error)
        default = root or Path.home() / "ai-labs-workspace"
        return page(request, "setup.html", current=root, default=default, problem=problem)

    @app.post("/api/setup")
    def setup(body: Setup):
        source, path = body.source.strip(), body.path.strip()
        local = Path(source).expanduser() if source else None
        if local and (local / ".git").exists():
            ws = Workspace.create(local.resolve())
        elif not path:
            raise HTTPException(400, "Enter a folder for the workspace.")
        else:
            root = Path(path).expanduser().resolve()
            if not source:
                ws = Workspace.create(root)
            else:
                url = str(local.resolve()) if local.exists() else source
                ws = Workspace.clone(url, root)
        config.save_settings(workspace=ws.root)
        app.state.sync_problem = ""
        if app.state.autosaving:
            start_saving(app)
        return {"ok": True}

    @app.get("/")
    def home(request: Request):
        events = _workspace().events()
        return page(
            request,
            "map.html",
            map=_map(course, events),
            streak=progress.streak(events, date.today()),
            due=len(progress.due_questions(course, events, datetime.now(UTC))),
        )

    @app.get("/review")
    def review_page(request: Request):
        events = _workspace().events()
        due = progress.due_questions(course, events, datetime.now(UTC))
        return page(request, "review.html", questions=due)

    @app.get("/lesson/{track}/{name}")
    def lesson_page(request: Request, track: str, name: str):
        lesson = find_lesson(f"{track}/{name}")
        events = _workspace().events()
        line = _lesson_line(course, lesson, events)
        card = templates.env.get_template("_parts.html").module.card
        cards = {stop["slug"]: str(card(stop, line["color"])) for stop in line["stops"]}
        # The page has its own title, so drop the theory's first heading.
        theory = _render_course_text(lesson, re.sub(r"\A\s*# .*", "", lesson.theory), cards)
        known = {other.id: other for other in course.lessons}
        missing = [
            known[need]
            for need in lesson.needs
            if need in known and not progress.lesson_done(known[need], events)
        ]
        context = {"lesson": lesson, "line": line, "theory": theory, "missing": missing}
        context["next_lesson"] = _next_lesson(course, lesson)
        context["prev_lesson"] = _prev_lesson(course, lesson)
        return page(request, "lesson.html", **context)

    @app.get("/lesson/{track}/{name}/assets/{file:path}")
    def asset(track: str, name: str, file: str):
        lesson = find_lesson(f"{track}/{name}")
        if scene := SCENE_FILE.fullmatch(file):
            try:
                return JSONResponse(resolve_scene(lesson.path, scene[1]))
            except (OSError, ValueError, KeyError, TypeError):
                raise HTTPException(404, "This diagram could not be loaded.") from None
        root = (lesson.path / "assets").resolve()
        target = (root / file).resolve()
        if not target.is_relative_to(root) or not target.is_file():
            raise HTTPException(404, "No such file.")
        return FileResponse(target)

    @app.get("/exercise/{track}/{name}/{slug}")
    def exercise_page(request: Request, track: str, name: str, slug: str):
        exercise = find_exercise(f"{track}/{name}/{slug}")
        ws = _workspace()
        lesson = course.lesson(f"{track}/{name}")
        folder = ws.exercise_dir(exercise)
        context = {
            "exercise": exercise,
            # The page has its own title, so a brief's first heading would repeat it.
            "brief": _render_course_text(lesson, re.sub(r"\A\s*# .*", "", exercise.brief)),
            "lesson": lesson,
            "line": _lesson_line(course, lesson, ws.events(), exercise.id),
            "folder": folder,
            "opened": folder.is_dir(),
            "has_editor": find_editor() is not None,
            "prev_step": _prev_step(lesson, exercise),
            "next_step": _next_step(course, lesson, exercise),
        }
        if folder.is_dir() and exercise.kind == "review":
            context["files"] = _review_files(exercise, folder)
            context["state"] = _findings_state(folder)
        if folder.is_dir() and exercise.kind == "design":
            context["state"] = _design_state(exercise, folder)
        return page(request, "exercise.html", **context)

    @app.post("/api/open")
    def open_exercise(body: Ref):
        exercise = find_exercise(body.id)
        return {"path": str(_workspace().open_exercise(exercise))}

    @app.post("/api/editor")
    def open_editor(body: Ref):
        folder = opened(find_exercise(body.id))
        command = find_editor()
        if command:
            try:
                subprocess.Popen(
                    [*command, str(folder)],
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
                return {"message": f"Opened in {Path(command[0]).name}."}
            except OSError:
                pass
        raise HTTPException(409, f"No editor found. Open this folder yourself: {folder}")

    @app.get("/api/version")
    def version(id: str):
        return {"version": _files_version(_workspace().exercise_dir(find_exercise(id)))}

    @app.post("/api/check")
    def run_check(body: Ref):
        exercise = find_exercise(body.id)
        folder = opened(exercise)
        ws = _workspace()
        seen = _files_version(folder)  # taken first, so an edit made during the run is re-checked
        result = checks.check(exercise, folder)
        ws.record("check", exercise.id, result.passed)
        if result.passed:
            _note_sync(app, sync.push(ws))
        lesson = course.lesson(exercise.id.rsplit("/", 1)[0])
        return {
            "passed": result.passed,
            "summary": result.summary,
            "first_failure": result.first_failure,
            "output": result.output,
            "details": result.details,
            "sync": app.state.sync_problem,
            "version": seen,
            "next": _next_step(course, lesson, exercise),
        }

    @app.post("/api/quiz")
    def quiz(body: Answer):
        try:
            question = course.question(body.id)
        except KeyError:
            raise HTTPException(404, "No such question.") from None
        correct = body.answer == question.answer
        _workspace().record("quiz", question.id, correct)
        return {
            "correct": correct,
            "answer": question.answer,
            "why": str(render_markdown(question.why)),
        }

    @app.get("/api/findings")
    def findings(id: str):
        return _findings_state(opened(find_exercise(id, "review")))

    @app.post("/api/findings")
    def save_findings(body: Findings):
        exercise = find_exercise(body.id, "review")
        folder = opened(exercise)
        with files_lock:
            file = folder / "answer.toml"
            _load_toml(file)
            if body.version != _version(_read(file)):
                raise HTTPException(
                    409, "answer.toml changed on disk. Reload the page, then try again."
                )
            names = {f["name"] for f in _review_files(exercise, folder)}
            if any(f.file not in names or f.line < 1 for f in body.findings):
                raise HTTPException(400, "That file or line is not part of this exercise.")
            file.write_text(
                "".join(
                    f"[[finding]]\nfile = {_toml_string(f.file)}\nline = {f.line}\n"
                    f"why = {_toml_string(f.why)}\n\n"
                    for f in body.findings
                )
            )
        return _findings_state(folder)

    @app.get("/api/design")
    def design(id: str):
        exercise = find_exercise(id, "design")
        return _design_state(exercise, opened(exercise))

    @app.post("/api/design")
    def save_design(body: Design):
        exercise = find_exercise(body.id, "design")
        folder = opened(exercise)
        file = folder / "design.md"
        with files_lock:
            if body.version != _version(_read(file)):
                raise HTTPException(
                    409,
                    "design.md changed in your editor, so this text was not saved. "
                    "Copy your changes, then reload the page.",
                )
            file.write_text(body.text.replace("\r\n", "\n"))
        return _design_state(exercise, folder)

    @app.post("/api/grade")
    def grade(body: Grade):
        exercise = find_exercise(body.id, "design")
        folder = opened(exercise)
        ids = [c["id"] for c in _design_state(exercise, folder)["criteria"]]
        if body.criterion not in ids or body.grade not in checks.GRADES:
            raise HTTPException(400, "Write enough of the design first, then grade each criterion.")
        file = folder / "grades.toml"
        with files_lock:
            grades = _load_toml(file).get("grades", {})
            grades = (grades if isinstance(grades, dict) else {}) | {body.criterion: body.grade}
            file.write_text(
                "[grades]\n"
                + "".join(
                    f"{_toml_string(k)} = {_toml_string(str(v))}\n" for k, v in grades.items()
                )
            )
        return _design_state(exercise, folder)

    return app


def serve(course: Course, port: int = 4242, open_browser: bool = True) -> int:
    """Pull, start Autosave, run uvicorn on 127.0.0.1 until Ctrl+C, then stop Autosave (pushes).

    Returns an exit code. Prints one clear line if the port is taken.
    """
    sock = socket.socket()
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        sock.bind(("127.0.0.1", port))
    except OSError:
        sock.close()
        print(f"Port {port} is in use. Try: lab start --port {port + 1}")
        return 1
    url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    app = create_app(course)
    app.state.autosaving = True

    def interrupt(*_):
        raise KeyboardInterrupt

    # uvicorn re-raises the signal that stopped it. Without this, SIGTERM would skip the push.
    in_main = threading.current_thread() is threading.main_thread()
    previous = signal.signal(signal.SIGTERM, interrupt) if in_main else None
    timer = threading.Timer(0.5, webbrowser.open, [url])
    try:
        start_saving(app)
        if app.state.sync_problem:
            print(app.state.sync_problem)
        print(f"AI Labs on {url} (Ctrl+C to stop)", flush=True)
        if open_browser:
            timer.start()
        uvicorn.Server(uvicorn.Config(app, log_level="warning")).run(sockets=[sock])
    except KeyboardInterrupt:
        pass
    finally:
        timer.cancel()
        sock.close()
        if app.state.autosave:
            result = app.state.autosave.stop()
            if not result.ok:
                print(result.message)
        if in_main:
            signal.signal(signal.SIGTERM, previous)
    return 0
