import json
import os
import re
import shutil
import socket
import tomllib
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from ailabs import config, sync
from ailabs.course import Course, Stage
from ailabs.web import server
from ailabs.web.server import create_app, find_editor, serve
from ailabs.workspace import Workspace

LESSON = "demo/01-adding"
BUILD, REVIEW, DESIGN = (f"{LESSON}/{s}-add" for s in ("build", "review", "design"))
HEADERS = {"X-Lab": "1"}


def client_for(course: Course) -> TestClient:
    return TestClient(create_app(course), base_url="http://127.0.0.1", follow_redirects=False)


@pytest.fixture
def client(course):
    return client_for(course)


@pytest.fixture
def ws(tmp_path):
    workspace = Workspace.create(tmp_path / "ws")
    config.save_settings(workspace=workspace.root)
    return workspace


def post(client, url, **body):
    return client.post(url, json=body, headers=HEADERS)


def opened(client, exercise_id):
    response = post(client, "/api/open", id=exercise_id)
    assert response.status_code == 200
    return response.json()["path"]


def events(ws, type):
    return [e for e in ws.events() if e["type"] == type]


# Safety


@pytest.mark.parametrize("host", ["evil.example", "127.0.0.1.evil.example", "127.0.0.1:1@evil"])
def test_other_hosts_are_rejected(client, ws, host):
    assert client.get("/", headers={"Host": host}).status_code == 400


@pytest.mark.parametrize("host", ["127.0.0.1:4242", "localhost:8000"])
def test_local_hosts_are_served(client, ws, host):
    assert client.get("/", headers={"Host": host}).status_code == 200


@pytest.mark.parametrize(
    "url",
    ["setup", "open", "editor", "check", "quiz", "findings", "design", "grade"],
)
def test_every_post_needs_the_lab_header(client, ws, url):
    assert client.post(f"/api/{url}", json={"id": BUILD}).status_code == 403
    assert not ws.events()


@pytest.mark.parametrize(
    "url",
    [
        f"/lesson/{LESSON}/assets/%2e%2e/lesson.toml",
        f"/lesson/{LESSON}/assets/..%2f..%2ftrack.toml",
        f"/lesson/{LESSON}/assets/%2fetc%2fhosts",
        "/lesson/demo/nope",
        "/exercise/demo/01-adding/nope",
        "/api/version?id=../../etc",
        "/static/%2e%2e/server.py",
    ],
)
def test_unknown_ids_and_traversal_are_rejected(client, ws, url):
    assert client.get(url).status_code == 404


def test_unknown_id_in_a_post_is_rejected(client, ws):
    assert post(client, "/api/open", id="../../x").status_code == 404
    assert post(client, "/api/quiz", id="nope#q", answer=0).status_code == 404


def test_pages_allow_only_required_runner_csp(client, ws):
    csp = client.get("/").headers["content-security-policy"]
    assert "default-src 'self'" in csp
    assert "worker-src 'self' blob: https://cdn.jsdelivr.net/pyodide/" in csp
    assert "script-src 'self' https://cdn.jsdelivr.net/pyodide/ 'wasm-unsafe-eval'" in csp
    assert "connect-src 'self' https://cdn.jsdelivr.net/pyodide/" in csp
    assert "'unsafe-eval'" not in csp
    assert "*" not in csp


# Setup


def test_first_run_goes_to_setup(client):
    assert client.get("/").headers["location"] == "/setup"
    assert client.get(f"/lesson/{LESSON}").headers["location"] == "/setup"
    assert post(client, "/api/open", id=BUILD).status_code == 409
    assert "Start fresh" in client.get("/setup").text


def test_start_fresh_needs_no_restart(client, tmp_path):
    assert post(client, "/api/setup", path=str(tmp_path / "new")).status_code == 200
    assert config.load_settings().workspace == tmp_path / "new"
    assert client.get("/").status_code == 200


def test_existing_repo_on_disk_is_used_in_place(client, ws, tmp_path):
    other = Workspace.create(tmp_path / "other")
    assert post(client, "/api/setup", source=str(other.root)).status_code == 200
    assert config.load_settings().workspace == other.root


def test_existing_bare_repo_is_cloned(client, tmp_path):
    bare = tmp_path / "bare.git"
    os.system(f"git init -q --bare '{bare}'")
    response = post(client, "/api/setup", source=str(bare), path=str(tmp_path / "clone"))
    assert response.status_code == 200
    assert config.load_settings().workspace == tmp_path / "clone"


def test_setup_failures_say_what_to_do(client, tmp_path):
    (tmp_path / "full").mkdir()
    (tmp_path / "full" / "a.txt").write_text("x")
    for body in ({"path": str(tmp_path / "full")}, {"source": "-x", "path": str(tmp_path / "c")}):
        response = post(client, "/api/setup", **body)
        assert response.status_code == 409 and response.json()["message"]
    (tmp_path / "file").write_text("x")
    response = post(client, "/api/setup", path=str(tmp_path / "file" / "ws"))
    assert response.status_code == 409 and response.json()["message"]
    assert post(client, "/api/setup").status_code == 400
    assert config.load_settings().workspace is None


# Pages


def test_new_learner_is_led_to_the_first_exercise(client, ws):
    page = client.get("/").text
    assert 'Welcome. <span class="h2-under">Start here.<svg class="brush-line"' in page
    assert f'href="/exercise/{BUILD}">Start the first exercise' in page
    assert page.count(f'href="/lesson/{LESSON}"') == 2  # the lesson card and "read it first"
    assert "start here" in page and "Streak" not in page


def test_map_follows_the_stages_with_an_illustration_per_lesson(course, ws):
    first = course.lessons[0]
    second = replace(first, id="demo/02-more", title="More adding", exercises=[], quiz=[])
    track = replace(course.tracks[0], lessons=[first, second])
    stages = [Stage("Later things", "Then these.", [second]), Stage("Feet", "Begin.", [first])]
    mapped = server._map(Course([track], stages), [])["stages"]
    assert [s["title"] for s in mapped] == ["Later things", "Feet"]
    cards = [card for stage in mapped for card in stage["lessons"]]
    assert [(c["number"], c["id"]) for c in cards] == [(1, second.id), (2, first.id)]
    assert all(c["art"] and c["track"] == "Demo" for c in cards)
    page = client_for(Course([track], stages)).get("/").text
    assert "Later things" in page and "Then these." in page and "data-icon=" in page


def test_map_shows_progress_and_says_passed_in_words(client, course, ws):
    ws.record("check", BUILD, False)
    page = client.get("/").text
    assert 'Your <span class="h2-under">path<svg class="brush-line"' in page
    assert "0 of 1 lesson passed." in page and "you are here" in page
    assert "Streak: <strong>1</strong>" in page and "No questions due" in page
    for exercise in course.exercises:
        ws.record("check", exercise.id, True)
    for question in course.lessons[0].quiz:
        ws.record("quiz", question.id, True)
    page = client.get("/").text
    assert ">Passed</span>" in page and "you are here" not in page
    assert "Every exercise is passed." in page


def test_map_with_no_lessons(ws):
    assert "No lessons yet." in client_for(Course([])).get("/").text


def test_lesson_opens_without_new_words_box_and_marks_the_warm_up(client, ws):
    page = client.get(f"/lesson/{LESSON}").text
    assert "New words" not in page
    # Fixture theory does not mention "sum", so no margin note is shown for it.
    assert "What you get when you add." not in page
    main = page.split("<main", 1)[1]
    assert main.count(">Warm-up<") == 1
    assert (
        main.index('id="ex-build-add"') < main.index(">Warm-up<") < main.index('id="ex-debug-add"')
    )


def test_lesson_marks_first_term_occurrence_in_prose_and_skips_code_links_headings():
    from ailabs.course import Term

    terms = [
        Term("tool", "A Python function the model can ask for."),
        Term("tool call", "A request to run a tool."),
        Term("unused", "Never appears in the text."),
        Term("secret", "Only inside predict."),
    ]
    raw = (
        "<h2>About tools</h2>"
        "<p>See <code>tool</code> and <a href='/x'>tool</a>. "
        "Then use tools and a tool call. Tools again.</p>"
        '<details class="predict"><summary>Predict: what is a secret?</summary>'
        "<p>A secret stays hidden.</p></details>"
    )
    html, seen, headings = server._annotate_lesson_html(raw, terms)
    assert [t.name for t in seen] == ["tool", "tool call"]
    assert html.count('class="term-mark"') == 2
    assert 'id="term-tool">tools</mark>' in html
    assert 'id="term-tool-call">tool call</mark>' in html
    assert "unused" not in html and "Never appears" not in html
    assert "Only inside predict." not in html
    assert headings == [{"id": "sec-about-tools", "title": "About tools"}]
    assert "brush-line" in html


def test_lesson_sidebar_outline_follows_page_order(course, ws):
    client = client_for(course)
    page = client.get(f"/lesson/{LESSON}").text
    toc = page.split('class="toc-parts"', 1)[1].split("</ol>", 1)[0]
    order = [
        toc.index('href="#sec-where-it-breaks"'),
        toc.index('href="#ex-review-add"'),
        toc.index('href="#ex-design-add"'),
        toc.index('href="#quiz"'),
    ]
    assert order == sorted(order)
    assert ">Review<" in toc and ">Design<" in toc
    assert toc.count("Quiz") == 1


def test_unmet_needs_are_mentioned_and_never_block(course, ws):
    first = course.lessons[0]
    second = replace(
        first, id="demo/02-more", needs=[first.id, "demo/not-written"], exercises=[], quiz=[]
    )
    track = replace(course.tracks[0], lessons=[first, second])
    client = client_for(Course([track]))
    response = client.get("/lesson/demo/02-more")
    assert response.status_code == 200 and "builds on" in response.text
    for exercise in first.exercises:
        ws.record("check", exercise.id, True)
    for question in first.quiz:
        ws.record("quiz", question.id, True)
    assert "builds on" not in client.get("/lesson/demo/02-more").text


def test_lesson_places_cards_scene_and_quiz_inline(client, ws):
    page = client.get(f"/lesson/{LESSON}").text
    assert "[[" not in page
    main = page.split("<main", 1)[1]
    positions = [
        main.index(x) for x in ('class="scene"', 'id="ex-build-add"', 'id="sec-where-it-breaks"')
    ]
    assert positions == sorted(positions)
    assert f'data-scene="/lesson/{LESSON}/assets/adding.scene.json"' in main
    assert "<li>The sum comes back.</li>" in main
    for slug in ("build-add", "debug-add", "review-add", "design-add"):
        assert f'id="ex-{slug}"' in main
    assert "Not started" in main and 'class="predict"' in main
    assert "Because 1 + 1 is 2." not in page  # answers only after answering


def test_lesson_serves_its_assets(client, ws):
    response = client.get(f"/lesson/{LESSON}/assets/adding.scene.json")
    assert response.json()["title"] == "Adding two numbers"
    assert response.json()["icons"] == {}  # resolved by the server, with its artwork


def test_scene_json_embeds_artwork_and_bad_scenes_are_404(course, ws, tmp_path):
    lesson = course.lessons[0]
    icons = tmp_path / "assets" / "icons"
    icons.mkdir(parents=True)
    (icons / "bike.svg").write_text('<svg viewBox="0 0 100 100"><path d="M0 0L9 9"/></svg>')
    node = {"id": "a", "shape": "icon", "icon": "bike"}
    (tmp_path / "assets" / "good.scene.json").write_text(json.dumps({"nodes": [node]}))
    (tmp_path / "assets" / "bad.scene.json").write_text("{")
    track = replace(course.tracks[0], lessons=[replace(lesson, path=tmp_path)])
    client = client_for(Course([track]))
    url = f"/lesson/{LESSON}/assets/"
    good = client.get(url + "good.scene.json").json()
    assert good["icons"] == {"bike": [{"d": "M0 0L9 9", "fill": False}]}
    assert client.get(url + "bad.scene.json").status_code == 404
    assert client.get(url + "none.scene.json").status_code == 404


def test_stills_fall_back_to_their_caption(client, ws):
    page = client.get(f"/lesson/{LESSON}").text
    for name in ("parts", "budget"):
        still = page.split(f'assets/{name}.scene.json">')[1].split("</div>")[0]
        assert still.startswith("<p>")


def test_briefs_show_scenes(course, ws, tmp_path):
    lesson = course.lessons[0]
    path = tmp_path / "lesson"
    shutil.copytree(lesson.path, path)
    brief = path / "exercises" / "build-add" / "brief.md"
    brief.write_text("# Repeated title\n\nDo it.\n\n[[scene: adding]]\n")
    exercises = [replace(lesson.exercises[0], path=brief.parent), *lesson.exercises[1:]]
    track = replace(course.tracks[0], lessons=[replace(lesson, path=path, exercises=exercises)])
    page = client_for(Course([track])).get(f"/exercise/{BUILD}").text
    assert f'data-scene="/lesson/{LESSON}/assets/adding.scene.json"' in page
    assert "[[scene" not in page and "Repeated title" not in page


def test_setup_says_the_repo_is_committed_automatically(client):
    assert "committed automatically" in client.get("/setup").text


def test_relative_asset_links_and_broken_scenes(course, ws, tmp_path):
    lesson = course.lessons[0]
    path = tmp_path / "lesson"
    shutil.copytree(lesson.path, path)
    (path / "theory.md").write_text("![d](assets/a.svg)\n\n[[scene: missing]]\n")
    track = replace(course.tracks[0], lessons=[replace(lesson, path=path)])
    page = client_for(Course([track])).get(f"/lesson/{LESSON}").text
    assert f'src="/lesson/{LESSON}/assets/a.svg"' in page
    assert "This diagram could not be loaded." in page


def test_opening_creates_files_once_and_shows_the_path(client, ws):
    before = client.get(f"/exercise/{BUILD}").text
    assert "data-needs-open" in before and not ws.events()
    folder = opened(client, BUILD)
    after = client.get(f"/exercise/{BUILD}").text
    assert folder in after and "data-needs-open" not in after and "Copy path" in after


# Check, hints, editor, recheck


def test_check_records_and_pushes_only_on_pass(client, course, ws, monkeypatch):
    pushed = []
    monkeypatch.setattr(sync, "push", lambda w: pushed.append(w) or sync.SyncResult(True, "ok"))
    assert post(client, "/api/check", id=BUILD).status_code == 409  # not opened yet
    folder = ws.exercise_dir(course.exercise(BUILD))
    opened(client, BUILD)
    failed = post(client, "/api/check", id=BUILD).json()
    assert not failed["passed"] and failed["output"] and not pushed
    assert 0 < len(failed["first_failure"]) < len(failed["output"])
    shutil.copytree(course.exercise(BUILD).solution, folder, dirs_exist_ok=True)
    passed = post(client, "/api/check", id=BUILD).json()
    assert passed["passed"] and passed["sync"] == "" and len(pushed) == 1
    assert [e["passed"] for e in events(ws, "check")] == [False, True]
    next_ex = course.lessons[0].exercises[1]
    assert passed["next"] == {"url": f"/exercise/{next_ex.id}", "title": next_ex.title}


def test_next_step_after_exercise(course):
    lesson = course.lessons[0]
    first, last = lesson.exercises[0], lesson.exercises[-1]
    assert server._next_step(course, lesson, first) == {
        "url": f"/exercise/{lesson.exercises[1].id}",
        "title": lesson.exercises[1].title,
    }
    assert server._next_step(course, lesson, last) == {
        "url": f"/lesson/{lesson.id}#quiz",
        "title": "Quiz",
    }
    no_quiz = replace(lesson, quiz=[])
    second = replace(no_quiz, id="demo/02-more", title="More adding", exercises=[])
    two_lesson_course = Course([replace(course.tracks[0], lessons=[no_quiz, second])])
    assert server._next_step(two_lesson_course, no_quiz, last) == {
        "url": "/lesson/demo/02-more",
        "title": "More adding",
    }
    assert (
        server._next_step(Course([replace(course.tracks[0], lessons=[no_quiz])]), no_quiz, last)
        is None
    )


def test_sync_problem_is_shown_and_does_not_block(client, course, ws, monkeypatch):
    monkeypatch.setattr(sync, "push", lambda w: sync.SyncResult(False, "Could not push."))
    folder = opened(client, BUILD)
    shutil.copytree(course.exercise(BUILD).solution, folder, dirs_exist_ok=True)
    result = post(client, "/api/check", id=BUILD).json()
    assert result["passed"] and result["sync"] == "Could not push."
    assert "Could not push." in client.get("/").text


def test_version_changes_when_files_change(client, ws):
    url = f"/api/version?id={BUILD}"
    folder = opened(client, BUILD)
    first = client.get(url).json()["version"]
    assert client.get(url).json()["version"] == first
    with open(os.path.join(folder, "calc.py"), "a") as file:
        file.write("\n# edited\n")
    assert client.get(url).json()["version"] != first


def test_hints_start_hidden(client, ws):
    page = client.get(f"/exercise/{BUILD}").text
    assert page.count("<li hidden") == 3 and "Show a hint" in page


def test_editor_choice(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: f"/bin/{name}")
    monkeypatch.setenv("VISUAL", "vim")
    monkeypatch.setenv("EDITOR", "subl -w")
    assert find_editor() == ["subl", "-w"]  # a terminal editor is skipped
    monkeypatch.setenv("VISUAL", "zed")
    assert find_editor() == ["zed"]
    monkeypatch.delenv("VISUAL")
    monkeypatch.delenv("EDITOR")
    assert find_editor() == ["/bin/code"]
    monkeypatch.setattr(shutil, "which", lambda name: None)
    assert find_editor() is None


def test_open_in_editor_and_its_failures(client, ws, monkeypatch):
    calls = []
    folder = opened(client, BUILD)
    monkeypatch.setattr(server, "find_editor", lambda: ["code"])
    monkeypatch.setattr(server.subprocess, "Popen", lambda args, **_: calls.append(args))
    assert post(client, "/api/editor", id=BUILD).status_code == 200
    assert calls == [["code", folder]]
    monkeypatch.setattr(server, "find_editor", lambda: None)
    response = post(client, "/api/editor", id=BUILD)
    assert response.status_code == 409 and folder in response.json()["message"]
    assert "Open in editor" not in client.get(f"/exercise/{BUILD}").text


# Quiz and review


def test_quiz_answers_are_recorded_and_explained(client, ws):
    wrong = post(client, "/api/quiz", id=f"{LESSON}#q1", answer=0).json()
    assert not wrong["correct"] and wrong["answer"] == 1 and "Because" in wrong["why"]
    assert "What is 1 + 1?" in client.get("/review").text  # wrong answers are due at once
    assert post(client, "/api/quiz", id=f"{LESSON}#q1", answer=1).json()["correct"]
    assert [e["passed"] for e in events(ws, "quiz")] == [False, True]
    assert "No questions due" in client.get("/review").text


def test_review_counts_questions_due(client, ws):
    post(client, "/api/quiz", id=f"{LESSON}#q1", answer=0)
    assert '<strong class="count">1</strong> question due' in client.get("/review").text


# Fonts


def test_pages_load_fonts_from_this_server(client, ws):
    for url in ("/setup", "/review", f"/lesson/{LESSON}"):
        text = client.get(url).text
        assert "/static/fonts.css" in text, url
        assert "fonts.googleapis.com" not in text and "fonts.gstatic.com" not in text, url


def test_self_hosted_font_files_exist():
    static = server.HERE / "static"
    css = (static / "fonts.css").read_text()
    urls = re.findall(r'url\("([^"]+)"\)', css)
    assert len(urls) == 6 and "http" not in css
    for url in urls:
        assert (static / url).is_file(), url


# Review exercises


def test_findings_are_written_to_answer_toml(client, ws):
    folder = opened(client, REVIEW)
    page = client.get(f"/exercise/{REVIEW}").text
    assert 'data-file="calc.py"' in page and "Add finding on calc.py line 1" in page
    state = client.get(f"/api/findings?id={REVIEW}").json()
    why = 'the "default" list is shared\nacross calls \\ é 🙂 \x7f'
    finding = {"file": "calc.py", "line": 2, "why": why}
    saved = post(client, "/api/findings", id=REVIEW, version=state["version"], findings=[finding])
    assert saved.json()["findings"] == [finding]
    with open(os.path.join(folder, "answer.toml"), "rb") as file:
        assert tomllib.load(file)["finding"] == [finding]
    assert post(client, "/api/check", id=REVIEW).json()["passed"]


def test_findings_never_clobber_or_reach_outside(client, ws):
    folder = opened(client, REVIEW)
    answer = os.path.join(folder, "answer.toml")
    version = client.get(f"/api/findings?id={REVIEW}").json()["version"]
    bad = {"file": "../../x", "line": 1, "why": "x" * 20}
    assert (
        post(client, "/api/findings", id=REVIEW, version=version, findings=[bad]).status_code == 400
    )
    with open(answer, "a") as file:
        file.write("# typed in my editor\n")
    assert post(client, "/api/findings", id=REVIEW, version=version, findings=[]).status_code == 409
    with open(answer, "w") as file:
        file.write("not toml [")
    state = client.get(f"/api/findings?id={REVIEW}").json()
    assert "not valid TOML" in state["error"]
    response = post(client, "/api/findings", id=REVIEW, version=state["version"], findings=[])
    assert response.status_code == 409
    with open(answer) as file:
        assert file.read() == "not toml ["


def test_flaws_never_leak(client, ws):
    opened(client, REVIEW)
    for url in (f"/exercise/{REVIEW}", f"/api/findings?id={REVIEW}", f"/lesson/{LESSON}"):
        text = client.get(url).text
        assert "Shared default list" not in text and "created once" not in text
    assert "Shared default list" not in post(client, "/api/check", id=REVIEW).text


# Design exercises


def save_design(client, text):
    version = client.get(f"/api/design?id={DESIGN}").json()["version"]
    return post(client, "/api/design", id=DESIGN, version=version, text=text)


def test_model_answer_and_rubric_wait_for_enough_words(client, course, ws):
    opened(client, DESIGN)
    model = (course.exercise(DESIGN).solution / "design.md").read_text().split()
    secrets = ["Look for a stated limit.", " ".join(model[-4:])]
    short = save_design(client, "# Heading\none two")
    assert short.json()["words"] == 2 and not short.json()["model"]
    for text in (short.text, client.get(f"/exercise/{DESIGN}").text):
        assert not any(secret in text for secret in secrets)
    grade = {"id": DESIGN, "criterion": "overflow", "grade": "met"}
    assert post(client, "/api/grade", **grade).status_code == 400
    assert not post(client, "/api/check", id=DESIGN).json()["details"]

    ready = save_design(client, "one two three four five six").json()
    assert ready["model"] and [c["id"] for c in ready["criteria"]] == ["overflow", "errors"]


def test_grading_writes_grades_toml(client, ws):
    folder = opened(client, DESIGN)
    save_design(client, "one two three four five six")
    for criterion, grade in (("overflow", "met"), ("errors", "missed")):
        response = post(client, "/api/grade", id=DESIGN, criterion=criterion, grade=grade)
        assert response.status_code == 200
    with open(os.path.join(folder, "grades.toml"), "rb") as file:
        assert tomllib.load(file) == {"grades": {"overflow": "met", "errors": "missed"}}
    assert post(client, "/api/check", id=DESIGN).json()["passed"]
    bad = post(client, "/api/grade", id=DESIGN, criterion="overflow", grade="great")
    assert bad.status_code == 400


def test_design_save_never_overwrites_an_editor_change(client, ws):
    folder = opened(client, DESIGN)
    version = client.get(f"/api/design?id={DESIGN}").json()["version"]
    design = os.path.join(folder, "design.md")
    with open(design, "w") as file:
        file.write("from my editor")
    response = post(client, "/api/design", id=DESIGN, version=version, text="from the browser")
    assert response.status_code == 409
    with open(design) as file:
        assert file.read() == "from my editor"


def test_design_text_is_escaped(client, ws):
    opened(client, DESIGN)
    save_design(client, "</textarea><script>alert(1)</script> and some more words here")
    assert "<script>alert(1)" not in client.get(f"/exercise/{DESIGN}").text


def test_kind_specific_routes_reject_other_kinds(client, ws):
    assert client.get(f"/api/design?id={BUILD}").status_code == 404
    assert client.get(f"/api/findings?id={BUILD}").status_code == 404


# serve


class Saver:
    def __init__(self, ws, log):
        self.log = log

    def start(self):
        self.log.append("start")

    def stop(self):
        self.log.append("stop")
        return sync.SyncResult(False, "Could not push on exit.")


@pytest.fixture
def log(monkeypatch):
    log = []
    monkeypatch.setattr(sync, "Autosave", lambda ws: Saver(ws, log))
    monkeypatch.setattr(
        sync, "pull", lambda ws: log.append("pull") or sync.SyncResult(False, "Could not pull.")
    )
    return log


@pytest.mark.parametrize("ending", [None, KeyboardInterrupt])
def test_serve_pulls_autosaves_and_pushes_on_stop(course, ws, log, monkeypatch, capsys, ending):
    def run(self, sockets):
        assert sockets[0].getsockname()[0] == "127.0.0.1"
        log.append("run")
        if ending:
            raise ending

    monkeypatch.setattr(server.uvicorn.Server, "run", run)
    assert serve(course, port=0, open_browser=False) == 0
    assert log == ["pull", "start", "run", "stop"]
    out = capsys.readouterr().out
    assert "Could not pull." in out and "Could not push on exit." in out


def test_serve_starts_saving_after_setup(course, log, monkeypatch, tmp_path):
    def run(self, sockets):
        client = TestClient(self.config.app, base_url="http://127.0.0.1")
        assert post(client, "/api/setup", path=str(tmp_path / "ws")).status_code == 200
        assert "Could not pull." in client.get("/").text

    monkeypatch.setattr(server.uvicorn.Server, "run", run)
    assert serve(course, port=0, open_browser=False) == 0
    assert log == ["pull", "start", "stop"]


def test_serve_says_when_the_port_is_taken(course, capsys):
    with socket.socket() as taken:
        taken.bind(("127.0.0.1", 0))
        taken.listen()
        port = taken.getsockname()[1]
        assert serve(course, port=port, open_browser=False) == 1
    assert capsys.readouterr().out == f"Port {port} is in use. Try: lab start --port {port + 1}\n"


def test_scene_captions_are_escaped(course, tmp_path):
    lesson = course.lessons[0]
    (tmp_path / "assets").mkdir()
    scene = {"steps": [{"say": "<b>bold</b>"}]}
    (tmp_path / "assets" / "x.scene.json").write_text(json.dumps(scene))
    assert "&lt;b&gt;" in server._scene(replace(lesson, path=tmp_path), "x")


def test_lesson_page_links_to_the_next_lesson(course, ws):
    first = course.lessons[0]
    second = replace(first, id="demo/02-more", title="More adding")
    longer = Course([replace(course.tracks[0], lessons=[first, second])])
    client = TestClient(create_app(longer), base_url="http://127.0.0.1")
    first_html = client.get(f"/lesson/{first.id}").text
    assert "Next lesson:" in first_html and "More adding" in first_html
    assert "Next lesson:" not in client.get(f"/lesson/{second.id}").text
