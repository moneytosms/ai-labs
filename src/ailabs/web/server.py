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
import threading
import tomllib
import webbrowser
from datetime import UTC, date, datetime
from html.parser import HTMLParser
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
from ailabs.course import EXERCISE_MARK, SCENE_MARK, Course, Exercise, Lesson, Stage, Term
from ailabs.scenes import icon_file, load_scene, read_icon, resolve_scene
from ailabs.workspace import Workspace, WorkspaceError, files_lock

HERE = Path(__file__).parent
ALLOWED_HOST = re.compile(r"(127\.0\.0\.1|localhost)(:\d+)?", re.IGNORECASE)
CSP = (
    "default-src 'self'; "
    "img-src 'self' data:; "
    "style-src 'self' 'unsafe-inline'; "
    "worker-src 'self' blob: https://cdn.jsdelivr.net/pyodide/; "
    "script-src 'self' https://cdn.jsdelivr.net/pyodide/ 'wasm-unsafe-eval'; "
    "connect-src 'self' https://cdn.jsdelivr.net/pyodide/"
)
KIND_ICONS = {"build": "wrench", "debug": "bug", "review": "magnifier", "design": "ruler"}
BRUSH_PATHS = (
    "M2 9.5 Q48 5.2 104 8.6 T198 6.4",
    "M2 7.2 Q55 11.4 112 7.0 T198 9.2",
    "M3 8.8 Q42 4.6 92 9.4 Q148 11.8 197 5.8",
    "M2 6.8 Q64 9.8 128 6.2 T198 8.4",
)
GRAPHICAL_EDITORS = {"code", "code-insiders", "codium", "cursor", "zed", "zeditor", "windsurf"}
GRAPHICAL_EDITORS |= {"subl", "mate", "gedit", "kate", "gvim", "mvim", "idea", "pycharm"}
SCENE_FILE = re.compile(r"([a-z0-9-]+)\.scene\.json")
ANSWER_FILES = {"answer.toml", "grades.toml"}
# One pastel stage tint per stage, repeating.
STAGE_COLORS = ("green", "rose", "sand", "lime")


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
_default_fence = MARKDOWN.renderer.rules["fence"]


def _fence(tokens, idx, options, env) -> str:
    """A ```python run fence becomes an editable Python block, run in the browser by runner.js."""
    if tokens[idx].info.split() != ["python", "run"]:
        return _default_fence(tokens, idx, options, env)
    code = str(escape(tokens[idx].content.rstrip("\n")))
    return (
        '<div class="runner" data-runner>'
        f'<textarea aria-label="Python code" spellcheck="false">{code}</textarea>'
        '<div class="runner-bar">'
        '<button type="button" data-run>Run</button>'
        '<button type="button" data-reset>Reset</button>'
        "</div>"
        '<pre class="runner-out" role="status" hidden></pre>'
        "</div>\n"
    )


MARKDOWN.renderer.rules["fence"] = _fence


def render_markdown(text: str) -> Markup:
    """Course markdown to HTML. Course content is trusted; learner text never goes through here."""
    return Markup(MARKDOWN.render(text))


def render_inline_markdown(text: str) -> Markup:
    """Inline markdown (e.g. backtick code inside hints)."""
    return Markup(MARKDOWN.renderInline(text))


def _short_exercise_id(course: Course, exercise: Exercise) -> str:
    """Shortest part of exercise.id that uniquely matches one exercise in the CLI."""
    all_ids = [ex.id for ex in course.exercises]
    parts = exercise.id.split("/")
    for cand in (parts[-1], "/".join(parts[-2:]), exercise.id):
        if sum(1 for eid in all_ids if cand in eid) == 1:
            return cand
    return exercise.id


def _exercise_context(
    course: Course,
    exercise: Exercise,
    lesson: Lesson,
    events: list[dict],
    folder: Path | None = None,
    *,
    static_mode: bool = False,
) -> dict:
    opened = bool(folder and folder.is_dir())
    brief_source = re.sub(r"\A\s*# .*", "", exercise.brief)
    ctx = {
        "exercise": exercise,
        "short_id": _short_exercise_id(course, exercise),
        "brief": _render_course_text(lesson, brief_source),
        "lesson": lesson,
        "line": _lesson_line(course, lesson, events, exercise.id),
        "nav": _nav(course, events, lesson.id, exercise.id),
        "prev_step": _prev_step(lesson, exercise),
        "next_step": _next_step(course, lesson, exercise),
    }
    if static_mode:
        ctx["files"] = _review_files(exercise, exercise.starter)
    else:
        ctx["folder"] = folder
        ctx["opened"] = opened
        ctx["has_editor"] = find_editor() is not None
        if opened and exercise.kind == "review":
            ctx["files"] = _review_files(exercise, folder)
            ctx["state"] = _findings_state(folder)
        if opened and exercise.kind == "design":
            ctx["state"] = _design_state(exercise, folder)
    return ctx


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


def _kind_icon(lesson: Lesson, kind: str) -> list[dict]:
    name = KIND_ICONS.get(kind, "wrench")
    try:
        return read_icon(icon_file(lesson.path, name))
    except (OSError, ValueError, KeyError):
        return []


_ACTION_SENTENCE = re.compile(
    r"^(?:Now\s+|In\s+`[^`]+`,?\s+)?(?:Write|Fix|Open|Read|Run|Finish|Fill|Build|Design|Review|Make|Return|Ask|Find)\b",
    re.IGNORECASE,
)


def _exercise_blurb(exercise: Exercise) -> Markup:
    """One crisp sentence saying what to do, or empty if the brief doesn't state it cleanly."""
    try:
        raw = exercise.brief
    except OSError:
        return Markup("")
    text = re.sub(r"\A\s*# .*\n?", "", raw)
    in_fence = False
    paras: list[str] = []
    cur: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            if cur:
                paras.append(" ".join(cur))
                cur = []
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if not stripped:
            if cur:
                paras.append(" ".join(cur))
                cur = []
            continue
        if stripped.startswith("#") or stripped.startswith("|") or SCENE_MARK.fullmatch(stripped):
            if cur:
                paras.append(" ".join(cur))
                cur = []
            continue
        cur.append(stripped)
    if cur:
        paras.append(" ".join(cur))
    for para in paras[:3]:
        for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z`\"'])", para):
            sent = sent.strip()
            if (
                not sent.endswith(":")
                and "`" in sent
                and _ACTION_SENTENCE.match(sent)
                and 18 <= len(sent) <= 130
            ):
                if sent.startswith("Now "):
                    sent = sent[4].upper() + sent[5:]
                return Markup(MARKDOWN.renderInline(sent))
    return Markup("")


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "section"


def _brush_svg(idx: int) -> str:
    d = BRUSH_PATHS[idx % len(BRUSH_PATHS)]
    return (
        '<svg class="brush-line" viewBox="0 0 200 14" preserveAspectRatio="none" '
        f'aria-hidden="true"><path d="{d}"/></svg>'
    )


def brush_heading(text: str, idx: int = 0) -> Markup:
    """Wrap the first words of a heading with a hand-drawn brush underline SVG."""
    words = text.split()
    if not words:
        return Markup("")
    lead_count = len(words) if len(words) <= 2 else 2
    if len(words) >= 4 and len(" ".join(words[:2])) < 11:
        lead_count = 3
    lead = escape(" ".join(words[:lead_count]))
    rest = escape(" ".join(words[lead_count:]))
    tail = f" {rest}" if rest else ""
    return Markup(f'<span class="h2-under">{lead}{_brush_svg(idx)}</span>{tail}')


def _term_pattern(terms: list[Term]) -> re.Pattern[str] | None:
    if not terms:
        return None
    ordered = sorted(terms, key=lambda t: len(t.name), reverse=True)
    alt = "|".join(re.escape(t.name) for t in ordered)
    return re.compile(rf"(?<![\w-])({alt})(?:s|es)?(?![\w-])", re.IGNORECASE)


def _plain_text(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html)).strip()


def _format_h2(inner_html: str, idx: int) -> str:
    plain = _plain_text(inner_html)
    # If the heading is plain text (no inline tags), underline just its first words.
    if "<" not in inner_html and "&" not in inner_html:
        return str(brush_heading(plain, idx))
    return f'<span class="h2-under">{inner_html}{_brush_svg(idx)}</span>'


class _TheoryAnnotator(HTMLParser):
    """Marks each term where it first appears in prose and adds brush underlines to h2 headings."""

    SKIP_TAGS = {
        "code",
        "pre",
        "a",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "summary",
        "script",
        "style",
        "svg",
    }
    VOID_TAGS = {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "source",
        "track",
        "wbr",
    }

    def __init__(self, terms: list[Term]) -> None:
        super().__init__(convert_charrefs=False)
        self.terms = terms
        self.by_lower = {t.name.lower(): t for t in terms}
        self.seen: list[Term] = []
        self.seen_keys: set[str] = set()
        self.pattern = _term_pattern(terms)
        self.out: list[str] = []
        self.stack: list[tuple[str, bool]] = []  # (tag, skip_terms)
        self.block_buf: list[str] | None = None
        self.block_tag: str | None = None
        self.block_notes: list[Term] = []
        self.h2_buf: list[str] | None = None
        self.h2_idx = 0
        self.used_ids: set[str] = set()
        self.headings: list[dict] = []

    def _skip_active(self) -> bool:
        return any(skip for _, skip in self.stack)

    def _emit(self, chunk: str) -> None:
        if self.h2_buf is not None:
            self.h2_buf.append(chunk)
        elif self.block_buf is not None:
            self.block_buf.append(chunk)
        else:
            self.out.append(chunk)

    def _unique_id(self, base: str) -> str:
        candidate = base
        n = 2
        while candidate in self.used_ids:
            candidate = f"{base}-{n}"
            n += 1
        self.used_ids.add(candidate)
        return candidate

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        raw = self.get_starttag_text() or f"<{tag}>"
        attr_map = {k: (v or "") for k, v in attrs}
        classes = set(attr_map.get("class", "").split())
        depth = len(self.stack)

        # Start buffering top-level prose blocks (p, ul, ol) outside skipped containers.
        if depth == 0 and tag in ("p", "ul", "ol"):
            self.block_tag = tag
            self.block_buf = [raw]
            self.block_notes = []
        elif depth == 0 and tag == "h2":
            self.h2_buf = []
        else:
            self._emit(raw)

        if tag not in self.VOID_TAGS:
            skip = tag in self.SKIP_TAGS or (
                (tag == "details" and "predict" in classes)
                or (tag == "div" and bool(classes & {"runner", "scene"}))
                or (tag == "section" and "card" in classes)
            )
            self.stack.append((tag, skip))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._emit(self.get_starttag_text() or f"<{tag}/>")

    def handle_endtag(self, tag: str) -> None:
        if self.stack:
            for i in range(len(self.stack) - 1, -1, -1):
                if self.stack[i][0] == tag:
                    self.stack.pop(i)
                    break

        if self.h2_buf is not None and tag == "h2" and not self.stack:
            inner = "".join(self.h2_buf)
            self.h2_buf = None
            title = _plain_text(inner)
            sec_id = self._unique_id(f"sec-{_slugify(title)}")
            self.headings.append({"id": sec_id, "title": title})
            rendered = _format_h2(inner, self.h2_idx)
            self.h2_idx += 1
            self.out.append(f'<h2 id="{sec_id}">{rendered}</h2>')
            return

        if self.block_buf is not None and tag == self.block_tag and not self.stack:
            self.block_buf.append(f"</{tag}>")
            block_html = "".join(self.block_buf)
            notes = self.block_notes
            self.block_buf = None
            self.block_tag = None
            self.block_notes = []
            if notes:
                items = "".join(
                    '<div class="margin-note" '
                    f'data-term="term-{_slugify(t.name)}">'
                    f'<span class="margin-term">{escape(t.name)}</span> '
                    f'<span class="margin-meaning">{escape(t.meaning)}</span>'
                    "</div>"
                    for t in notes
                )
                self.out.append(
                    f'<div class="prose-row has-note">{block_html}'
                    f'<aside class="term-notes" aria-label="Word definitions">{items}</aside>'
                    "</div>"
                )
            else:
                self.out.append(block_html)
            return

        self._emit(f"</{tag}>")

    def handle_data(self, data: str) -> None:
        if (
            self.block_buf is None
            or self.h2_buf is not None
            or self._skip_active()
            or not self.pattern
            or len(self.seen_keys) == len(self.by_lower)
        ):
            self._emit(data)
            return

        def replace(match: re.Match[str]) -> str:
            key = match.group(1).lower()
            term = self.by_lower.get(key)
            if not term or key in self.seen_keys:
                return match.group(0)
            self.seen_keys.add(key)
            self.seen.append(term)
            self.block_notes.append(term)
            slug = _slugify(term.name)
            return f'<mark class="term-mark" id="term-{slug}">{match.group(0)}</mark>'

        self._emit(self.pattern.sub(replace, data))

    def handle_entityref(self, name: str) -> None:
        self._emit(f"&{name};")

    def handle_charref(self, name: str) -> None:
        self._emit(f"&#{name};")

    def handle_comment(self, data: str) -> None:
        self._emit(f"<!--{data}-->")

    def result(self) -> tuple[str, list[Term], list[dict]]:
        if self.block_buf is not None:
            self.out.extend(self.block_buf)
        if self.h2_buf is not None:
            self.out.extend(self.h2_buf)
        return "".join(self.out), self.seen, self.headings


def _annotate_lesson_html(html: str, terms: list[Term]) -> tuple[str, list[Term], list[dict]]:
    """Mark first term occurrences with margin notes and add brush underlines to h2 headings."""
    parser = _TheoryAnnotator(terms)
    parser.feed(html)
    parser.close()
    return parser.result()


def _lesson_outline(
    html: str,
    headings: list[dict],
    stops: list[dict],
    has_quiz: bool,
) -> list[dict]:
    """Ordered lesson parts for the left sidebar: headings, exercises, and quiz."""
    by_slug = {s["slug"]: s for s in stops}
    by_heading = {h["id"]: h for h in headings}
    outline: list[dict] = []
    for match in re.finditer(r'id="(sec-[^"]+|ex-[^"]+)"', html):
        token = match.group(1)
        if token in by_heading:
            h = by_heading[token]
            outline.append({"id": h["id"], "title": h["title"], "kind": "read"})
        elif token.startswith("ex-"):
            slug = token.removeprefix("ex-")
            if stop := by_slug.get(slug):
                outline.append(
                    {
                        "id": token,
                        "title": stop["title"],
                        "kind": stop["kind"],
                        "exercise_id": stop["id"],
                        "state": stop["state"],
                    }
                )
    if has_quiz:
        outline.append({"id": "quiz", "title": "Quiz", "kind": "quiz"})
    return outline


def _enhance_predict(html: str) -> str:
    """Wrap the summary text in predict blocks with a marker label and reveal cue."""

    def repl(match: re.Match[str]) -> str:
        inner = match.group(1)
        question = re.sub(r"^\s*Predict:\s*", "", inner, flags=re.IGNORECASE)
        if question and question[0].islower() and not question.startswith("<code>"):
            question = question[0].upper() + question[1:]
        return (
            '<summary class="predict-summary">'
            '<span class="predict-mark" aria-hidden="true">'
            '<svg viewBox="0 0 48 62" width="50" height="64" fill="none">'
            '<path d="M12 19 C11 8, 36 6, 36 20 C36 30, 24 31, 24 42" '
            'stroke="currentColor" stroke-width="6.2" stroke-linecap="round"/>'
            '<circle cx="24" cy="54" r="4.2" fill="currentColor"/>'
            "</svg>"
            "</span>"
            '<span class="predict-head">'
            '<span class="predict-kicker">pause &amp; predict</span>'
            f'<span class="predict-q">{question}</span>'
            '<span class="predict-toggle">'
            '<span class="when-closed">Show answer</span>'
            '<span class="when-open">Hide answer</span>'
            "</span>"
            "</span>"
            "</summary>"
        )

    return re.sub(
        r'(<details class="predict">\s*)<summary>(.*?)</summary>',
        lambda m: (
            m.group(1)
            + repl(re.match(r"<summary>(.*?)</summary>", f"<summary>{m.group(2)}</summary>", re.S))
        ),
        html,
        flags=re.DOTALL,
    )


def _lesson_context(
    course: Course,
    lesson: Lesson,
    events: list[dict],
    card_macro,
    *,
    static_mode: bool = False,
) -> dict:
    """Build the full template context for lesson.html (shared by server and static site)."""
    line = _lesson_line(course, lesson, events)
    cards = {stop["slug"]: str(card_macro(stop, line["color"])) for stop in line["stops"]}
    body = re.sub(r"\A\s*# .*", "", lesson.theory)
    marked = EXERCISE_MARK.sub(lambda m: f"<!--exercise:{m[1]}-->", body)
    marked = SCENE_MARK.sub(lambda m: f"<!--scene:{m[1]}-->", marked)
    raw_html = str(render_markdown(marked))
    annotated_html, seen_terms, headings = _annotate_lesson_html(raw_html, lesson.terms)
    annotated_html = _enhance_predict(annotated_html)
    replaced = re.sub(
        r"<!--(exercise|scene):([a-z0-9-]+)-->",
        lambda m: cards.get(m[2], "") if m[1] == "exercise" else _scene(lesson, m[2]),
        annotated_html,
    )
    assets = rf"\1=\2/lesson/{lesson.id}/assets/"
    theory = Markup(re.sub(r"""(src|href)=(["'])(?:\./)?assets/""", assets, replaced))
    outline = _lesson_outline(replaced, headings, line["stops"], bool(lesson.quiz))
    seen_names = {t.name.lower() for t in seen_terms}
    recap_terms = [t for t in lesson.terms if t.name.lower() in seen_names][:5]
    known = {other.id: other for other in course.lessons}
    if static_mode:
        missing = [other for other in course.path if other.id in lesson.needs]
    else:
        missing = [
            known[need]
            for need in lesson.needs
            if need in known and not progress.lesson_done(known[need], events)
        ]
    next_h2_idx = len(headings)
    return {
        "lesson": lesson,
        "line": line,
        "nav": _nav(course, events, lesson.id),
        "theory": theory,
        "outline": outline,
        "recap_terms": recap_terms,
        "missing": missing,
        "prev_lesson": _prev_lesson(course, lesson),
        "next_lesson": _next_lesson(course, lesson),
        "quiz_h2_idx": next_h2_idx,
        "sources_h2_idx": next_h2_idx + (1 if lesson.quiz else 0),
    }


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
            "icon": _kind_icon(lesson, ex.kind),
            "blurb": _exercise_blurb(ex),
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


def _art(lesson: Lesson, used: set[str]) -> tuple[str, list[dict]]:
    """The illustration for a lesson stop: its name and paths, from the first unused icon."""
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
        return name, paths
    return "", []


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


def _nav(
    course: Course, events: list[dict], current_lesson: str = "", current_exercise: str = ""
) -> list[dict]:
    """Every stage and lesson for the slide-in progress drawer."""
    passed = progress.passed_ids(events)
    opened = {e["id"] for e in events}
    used: set[str] = set()
    stages, number = [], 0
    for index, stage in enumerate(_stages(course)):
        items = []
        for lesson in stage.lessons:
            number += 1
            exercises = [
                {
                    "id": ex.id,
                    "slug": ex.id.rsplit("/", 1)[1],
                    "title": ex.title,
                    "kind": ex.kind,
                    "state": "Passed"
                    if ex.id in passed
                    else "In progress"
                    if ex.id in opened
                    else "Not started",
                    "current": ex.id == current_exercise,
                }
                for ex in lesson.exercises
            ]
            _, art = _art(lesson, used)
            items.append(
                {
                    "id": lesson.id,
                    "number": number,
                    "title": lesson.title,
                    "art": art,
                    "total": len(exercises),
                    "done_count": sum(ex["state"] == "Passed" for ex in exercises),
                    "done": progress.lesson_done(lesson, events),
                    "current": lesson.id == current_lesson,
                    "exercises": exercises,
                    "has_quiz": bool(lesson.quiz),
                }
            )
        stages.append(
            {
                "number": index + 1,
                "color": STAGE_COLORS[index % len(STAGE_COLORS)],
                "title": stage.title,
                "summary": stage.summary,
                "lessons": items,
            }
        )
    return stages


def _map(course: Course, events: list[dict]) -> dict:
    """The home page sections: one per stage, with a card per lesson."""
    lessons = course.path
    suggested = progress.next_exercise(course, events)
    passed = progress.passed_ids(events)
    used: set[str] = set()
    stages, number = [], 0
    for index, stage in enumerate(_stages(course)):
        cards = []
        for lesson in stage.lessons:
            number += 1
            ex_ids = [ex.id for ex in lesson.exercises]
            art_name, art = _art(lesson, used)
            cards.append(
                {
                    "id": lesson.id,
                    "number": number,
                    "title": lesson.title,
                    "summary": lesson.summary,
                    "minutes": lesson.minutes,
                    "track": next(t.title for t in course.tracks if lesson in t.lessons),
                    "art_name": art_name,
                    "art": art,
                    "exercises": ex_ids,
                    "total": len(ex_ids),
                    "done_count": sum(ex_id in passed for ex_id in ex_ids),
                    "done": progress.lesson_done(lesson, events),
                }
            )
        stages.append(
            {
                "number": index + 1,
                "color": STAGE_COLORS[index % len(STAGE_COLORS)],
                "title": stage.title,
                "summary": stage.summary,
                "lessons": cards,
            }
        )
    return {
        "stages": stages,
        "next": suggested,
        "here": suggested.id.rsplit("/", 1)[0] if suggested else "",
        "new": not events,
        "lessons": len(lessons),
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
    templates.env.filters["inline_markdown"] = render_inline_markdown
    templates.env.filters["brush"] = brush_heading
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
        card = templates.env.get_template("_parts.html").module.card
        context = _lesson_context(course, lesson, events, card, static_mode=False)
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
        events = ws.events()
        lesson = course.lesson(f"{track}/{name}")
        folder = ws.exercise_dir(exercise)
        context = _exercise_context(course, exercise, lesson, events, folder, static_mode=False)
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
