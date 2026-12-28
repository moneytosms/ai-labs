"""The lab command. See "CLI" in Spec.md."""

import argparse
import getpass
import html
import os
import re
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import httpx

from ailabs import sync
from ailabs.checks import check
from ailabs.config import config_file, endpoint_env, load_settings, save_settings
from ailabs.course import EXERCISE_MARK, SCENE_MARK, ContentError, Lesson, load_course
from ailabs.progress import due_questions, lesson_done, next_exercise, passed_ids
from ailabs.scenes import load_scene
from ailabs.web.server import serve
from ailabs.workspace import Workspace, WorkspaceError, git


class CliError(Exception):
    """A problem the learner can fix. Printed without a traceback."""


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    if not hasattr(args, "func"):
        parser.print_help()
        return 1
    try:
        return args.func(args)
    except (CliError, WorkspaceError, ContentError) as e:
        print(e, file=sys.stderr)
        return 1


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lab", description="Learn AI engineering on your machine."
    )
    sub = parser.add_subparsers(metavar="command")

    p = sub.add_parser("start", help="run the web app")
    p.add_argument("--port", type=int, default=4242)
    p.add_argument("--no-browser", action="store_true", help="do not open a browser")
    p.set_defaults(func=cmd_start)

    p = sub.add_parser("init", help="set up a workspace")
    p.add_argument("path", nargs="?", help="default: ~/ai-labs-workspace")
    source = p.add_mutually_exclusive_group()
    source.add_argument("--repo", metavar="URL", help="clone an existing repo")
    source.add_argument("--github", metavar="NAME", help="create a private GitHub repo")
    p.set_defaults(func=cmd_init)

    sub.add_parser("list", help="tracks, lessons and exercises with their state").set_defaults(
        func=cmd_list
    )
    sub.add_parser("next", help="the suggested exercise").set_defaults(func=cmd_next)

    p = sub.add_parser("read", help="a lesson's theory as plain text")
    p.add_argument("lesson")
    p.set_defaults(func=cmd_read)

    p = sub.add_parser("open", help="create an exercise's files and print the brief")
    p.add_argument("exercise")
    p.set_defaults(func=cmd_open)

    p = sub.add_parser("check", help="run an exercise's check; push on pass")
    p.add_argument("exercise")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("hint", help="show a hint")
    p.add_argument("exercise")
    p.add_argument("n", nargs="?", type=int, default=1)
    p.set_defaults(func=cmd_hint)

    p = sub.add_parser("reset", help="restore an exercise's starter")
    p.add_argument("exercise")
    p.set_defaults(func=cmd_reset)

    p = sub.add_parser("run", help="run an exercise's main.py with the model endpoint set")
    p.add_argument("exercise")
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("quiz", help="a lesson's quiz, or the questions due")
    p.add_argument("lesson", nargs="?")
    p.set_defaults(func=cmd_quiz)

    sub.add_parser("save", help="commit and push now").set_defaults(func=cmd_save)

    p = sub.add_parser("config", help="show or change settings")
    p.add_argument("--base-url", metavar="URL")
    p.add_argument("--model", metavar="MODEL")
    p.add_argument("--api-key", action="store_true", help="prompt for the API key")
    p.set_defaults(func=cmd_config)

    sub.add_parser("doctor", help="check git, workspace, remote and model endpoint").set_defaults(
        func=cmd_doctor
    )
    return parser


def cmd_start(args: argparse.Namespace) -> int:
    if args.no_browser:
        port = args.port
        print(f"From your laptop, run: ssh -L {port}:127.0.0.1:{port} <user>@<host>")
    return serve(load_course(), port=args.port, open_browser=not args.no_browser)


def cmd_init(args: argparse.Namespace) -> int:
    root = Path(args.path).expanduser() if args.path else Path.home() / "ai-labs-workspace"
    root = root.absolute()
    ws = Workspace.clone(args.repo, root) if args.repo else Workspace.create(root)
    save_settings(workspace=str(root))
    print(f"Workspace ready at {root}")
    print("Everything in this repo is committed automatically.")
    status = git(ws.root, "status", "--porcelain", "-uall")
    uncommitted = len([line for line in status.stdout.splitlines() if line])
    if uncommitted:
        word = "file" if uncommitted == 1 else "files"
        print(
            f"{uncommitted} uncommitted {word} will be committed on the next save; "
            "move them or add them to .gitignore first."
        )
    if args.github:
        result = sync.create_github_repo(ws, args.github)
        print(result.message)
        if not result.ok:
            return 1
    print("Next: lab next")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    course = load_course()
    events = _workspace().events()
    passed = passed_ids(events)
    opened = {e["id"] for e in events if e["type"] == "open"}
    groups = [(stage.title, stage.lessons) for stage in course.stages]
    placed = {lesson.id for _, lessons in groups for lesson in lessons}
    loose = [lesson for lesson in course.path if lesson.id not in placed]
    if loose:
        groups.append(("Not on the path", loose))
    for title, lessons in groups:
        if not lessons:
            continue
        print(title)
        for lesson in lessons:
            done = " " + _paint("[done]", "32") if lesson_done(lesson, events) else ""
            print(f"  {lesson.id}  {lesson.title}{done}")
            for ex in lesson.exercises:
                if ex.id in passed:
                    state = _paint("passed", "32")
                elif ex.id in opened:
                    state = "open"
                else:
                    state = "new"
                print(f"    {ex.id}  {ex.title}  [{state}]")
    return 0


def cmd_next(args: argparse.Namespace) -> int:
    course = load_course()
    if not course.exercises:
        print("This course has no exercises yet.")
        return 0
    ex = next_exercise(course, _workspace().events())
    if ex is None:
        print("Every exercise is passed.")
        return 0
    print(f"Next: {ex.title} ({ex.id})")
    print(f"Run: lab open {ex.id}")
    return 0


def cmd_read(args: argparse.Namespace) -> int:
    lesson = _find(load_course().lessons, args.lesson, "lesson")
    if SCENE_MARK.search(lesson.theory):
        print("The drawings are in the web app: lab start")
    if lesson.terms:
        print("Terms")
        for term in lesson.terms:
            print(f"  {term.name}: {term.meaning}")
        print()
    print(_expand(lesson, lesson.theory))
    return 0


_CODE_BLOCK = r"^```[^\n]*\n.*?^```[ \t]*$|^~~~[^\n]*\n.*?^~~~[ \t]*$"
_PREDICT_BLOCK = (
    r'<details\s+class="predict">\s*<summary>(?P<summary>.*?)</summary>'
    r"(?P<body>.*?)</details>"
)
_BLOCK_RE = re.compile(rf"(?P<code>{_CODE_BLOCK})|(?P<predict>{_PREDICT_BLOCK})", re.M | re.S)
_CODE_BLOCK_RE = re.compile(_CODE_BLOCK, re.M | re.S)
_RUN_FENCE_RE = re.compile(r"^```python run[ \t]*$", re.M)
_PREDICT_PREFIX_RE = re.compile(r"^\s*predict\s*:\s*", re.I)


def _expand(lesson: Lesson, text: str) -> str:
    """Replace scene, exercise and predict blocks with plain text. Used for theory and briefs."""
    titles = {ex.id: ex.title for ex in lesson.exercises}
    answers: list[str] = []

    def scene(match: re.Match) -> str:
        name = match.group(1)
        try:
            data = load_scene(lesson.path, name)
        except FileNotFoundError as e:
            raise ContentError(f"{lesson.path}: no scene file for {name!r}") from e
        lines = [f"Scene: {data['title']}"]
        if "steps" in data:  # animated: captions in order
            lines += [f"  {n}. {step['say']}" for n, step in enumerate(data["steps"], 1)]
        else:  # still: one caption
            lines.append(f"  {data['caption']}")
        return "\n".join(lines)

    def exercise(match: re.Match) -> str:
        ex_id = f"{lesson.id}/{match.group(1)}"
        return f"Exercise: {titles.get(ex_id, match.group(1))}. Run: lab open {ex_id}"

    def expand_plain(part: str) -> str:
        part = SCENE_MARK.sub(scene, part)
        part = EXERCISE_MARK.sub(exercise, part)
        return html.unescape(part)

    def expand_with_code(part: str) -> str:
        pieces: list[str] = []
        pos = 0
        for match in _CODE_BLOCK_RE.finditer(part):
            pieces.append(expand_plain(part[pos : match.start()]))
            pieces.append(_RUN_FENCE_RE.sub("```python", match.group(0)))
            pos = match.end()
        pieces.append(expand_plain(part[pos:]))
        return "".join(pieces)

    parts: list[str] = []
    pos = 0
    for match in _BLOCK_RE.finditer(text):
        parts.append(expand_plain(text[pos : match.start()]))
        if match.group("code") is not None:
            parts.append(_RUN_FENCE_RE.sub("```python", match.group("code")))
        else:
            question = html.unescape(match.group("summary")).strip()
            question = _PREDICT_PREFIX_RE.sub("", question)
            number = len(answers) + 1
            answers.append(expand_with_code(match.group("body")).strip())
            parts.append(
                f"Predict: {question}\n"
                f'Decide before going on. Answer {number} is under "Predict answers" at the end.'
            )
        pos = match.end()
    parts.append(expand_plain(text[pos:]))

    result = "".join(parts).strip()
    if answers:
        numbered = []
        for n, answer in enumerate(answers, 1):
            lines = answer.splitlines()
            if not lines:
                numbered.append(f"{n}.")
            elif len(lines) == 1:
                numbered.append(f"{n}. {lines[0]}")
            else:
                rest = "\n".join(f"   {line}" if line else "" for line in lines[1:])
                numbered.append(f"{n}. {lines[0]}\n{rest}")
        result = f"{result}\n\nPredict answers\n\n" + "\n\n".join(numbered)
    return result


def cmd_open(args: argparse.Namespace) -> int:
    course = load_course()
    ex = _find(course.exercises, args.exercise, "exercise")
    lesson = course.lesson(ex.id.rpartition("/")[0])
    path = _workspace().open_exercise(ex)
    print(_expand(lesson, ex.brief).rstrip())
    print(f"\nFiles: {path}")
    print(f"Run: lab check {ex.id}")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    ex = _find(load_course().exercises, args.exercise, "exercise")
    ws = _workspace()
    work = ws.exercise_dir(ex)
    if not work.exists():
        raise CliError(f"{ex.id} is not open yet. Run: lab open {ex.id}")
    result = check(ex, work)
    ws.record("check", ex.id, passed=result.passed)
    if not result.passed:
        print(f"{_paint('FAIL', '31')} {ex.id}: {result.summary}")
        if result.first_failure:
            print(f"\nStart with the first problem:\n\n{result.first_failure}\n")
        for line in result.details:
            print(f"  {line}")
        print(f"Stuck? Run: lab hint {ex.id}")
        return 1
    print(f"{_paint('PASS', '32')} {ex.id}: {result.summary}")
    for line in result.details:
        print(f"  {line}")
    if ex.kind == "design":
        model = ex.solution / "design.md"
        if model.is_file():
            print(f"\nModel answer\n\n{model.read_text().strip()}")
    pushed = sync.push(ws)
    if not pushed.ok:
        print(pushed.message)
    print("Next: lab next")
    return 0


def cmd_hint(args: argparse.Namespace) -> int:
    ex = _find(load_course().exercises, args.exercise, "exercise")
    total = len(ex.hints)
    if total == 0:
        raise CliError(f"{ex.id} has no hints.")
    if not 1 <= args.n <= total:
        raise CliError(f"{ex.id} has {total} hints. Pick a number from 1 to {total}.")
    print(f"Hint {args.n} of {total}: {ex.hints[args.n - 1]}")
    if args.n < total:
        print(f"Next: lab hint {ex.id} {args.n + 1}")
    return 0


def cmd_reset(args: argparse.Namespace) -> int:
    ex = _find(load_course().exercises, args.exercise, "exercise")
    path = _workspace().reset_exercise(ex)
    print(f"Starter restored at {path}. Your old files are kept next to it as *.old-<time>.")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    ex = _find(load_course().exercises, args.exercise, "exercise")
    work = _workspace().exercise_dir(ex)
    if not (work / "main.py").is_file():
        raise CliError(f"No main.py in {work}. Nothing to run for {ex.id}.")
    env = {**os.environ, **endpoint_env(load_settings())}
    return subprocess.run([sys.executable, "main.py"], cwd=work, env=env).returncode


def cmd_quiz(args: argparse.Namespace) -> int:
    course = load_course()
    ws = _workspace()
    if args.lesson:
        questions = _find(course.lessons, args.lesson, "lesson").quiz
    else:
        questions = due_questions(course, ws.events(), datetime.now(UTC))
        if not questions:
            print("No questions due. Run: lab next")
            return 0
    results = []
    try:
        for q in questions:
            print(f"\n{q.prompt}")
            for n, option in enumerate(q.options, 1):
                print(f"  {n}. {option}")
            passed = _ask(len(q.options)) == q.answer
            ws.record("quiz", q.id, passed=passed)
            print(_paint("Correct.", "32") if passed else _paint("Not quite.", "31"))
            print(q.why)
            results.append(passed)
    except (EOFError, KeyboardInterrupt):
        print("\nStopped early. Answers so far are saved.")
        return 1
    print(f"\n{sum(results)} of {len(results)} right.")
    return 0 if all(results) else 1


def _ask(count: int) -> int:
    """Read a 1-based choice and return it 0-based."""
    while True:
        raw = input(f"Answer 1-{count}: ").strip()
        if raw.isdigit() and 1 <= int(raw) <= count:
            return int(raw) - 1
        print(f"Type a number from 1 to {count}.")


def cmd_save(args: argparse.Namespace) -> int:
    result = sync.push(_workspace())
    print(result.message)
    return 0 if result.ok else 1


def cmd_config(args: argparse.Namespace) -> int:
    changes: dict[str, object] = {}
    if args.base_url is not None:
        changes["base_url"] = args.base_url
    if args.model is not None:
        changes["model"] = args.model
    if args.api_key:
        changes["api_key"] = getpass.getpass("API key (input is hidden): ")
    settings = save_settings(**changes) if changes else load_settings()
    print(f"base url   {settings.base_url}")
    print(f"model      {settings.model}")
    print(f"api key    {'set' if settings.api_key else 'not set'}")
    print(f"workspace  {settings.workspace or 'not set'}")
    print(f"file       {config_file()}")
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    settings = load_settings()
    results: list[tuple[str, str, str]] = []  # (status, line, fix)

    if shutil.which("git"):
        results.append(("ok", "git: found", ""))
    else:
        results.append(("fail", "git: not found", "Install git, then run lab doctor again"))

    ws = None
    if settings.workspace is None:
        results.append(("fail", "workspace: not set", "Run: lab init"))
    else:
        try:
            ws = Workspace.open(settings.workspace)
            results.append(("ok", f"workspace: {ws.root}", ""))
        except WorkspaceError:
            results.append(("fail", f"workspace: {settings.workspace} is not one", "Run: lab init"))

    if ws and shutil.which("git"):
        remote = subprocess.run(
            ["git", "-C", str(ws.root), "remote", "get-url", "origin"],
            capture_output=True,
            text=True,
        )
        # The URL is not printed: it may carry credentials.
        if remote.returncode == 0:
            results.append(("ok", "remote: origin is set", ""))
        else:
            results.append(("ok", "remote: none, commits stay local", ""))

    results.append(("ok", f"api key: {'set' if settings.api_key else 'not set'}", ""))

    headers = {"Authorization": f"Bearer {settings.api_key}"} if settings.api_key else {}
    url = f"{settings.base_url.rstrip('/')}/models"
    try:
        httpx.get(url, headers=headers, timeout=5).raise_for_status()
        results.append(("ok", f"model endpoint: answered at {settings.base_url}", ""))
    except (httpx.HTTPError, httpx.InvalidURL):
        results.append(
            (
                "warn",
                f"model endpoint: no answer from {settings.base_url}",
                "Start your model server, or point lab config --base-url at a running one",
            )
        )

    for status, line, fix in results:
        print(f"{_status_tag(status)} {line}")
        if fix:
            print(f"     fix: {fix}")
    return 1 if any(status == "fail" for status, _, _ in results) else 0


def _status_tag(status: str) -> str:
    return {
        "ok": _paint("ok  ", "32"),
        "warn": _paint("warn", "33"),
        "fail": _paint("FAIL", "31"),
    }[status]


def _workspace() -> Workspace:
    settings = load_settings()
    if settings.workspace is None:
        raise CliError("No workspace yet. Run: lab init")
    return Workspace.open(settings.workspace)


def _find(items: list, query: str, kind: str):
    """A full id, or the only id that contains query."""
    for item in items:
        if item.id == query:
            return item
    matches = [item for item in items if query in item.id]
    if len(matches) == 1:
        return matches[0]
    if not matches:
        raise CliError(f"No {kind} matches {query!r}. See the ids with: lab list")
    listing = "\n".join(f"  {item.id}" for item in matches)
    raise CliError(f"{query!r} matches {len(matches)} {kind}s. Use one of:\n{listing}")


def _paint(text: str, code: str) -> str:
    """Color only on a terminal, and never when NO_COLOR is set."""
    if sys.stdout.isatty() and "NO_COLOR" not in os.environ:
        return f"\033[{code}m{text}\033[0m"
    return text


if __name__ == "__main__":
    sys.exit(main())
