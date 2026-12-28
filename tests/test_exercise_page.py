import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ailabs import config
from ailabs.course import Course, load_course
from ailabs.web.server import create_app
from ailabs.web.site import build
from ailabs.workspace import Workspace

FIXTURE = Path(__file__).parent / "fixtures" / "course"
LESSON = "demo/01-adding"
EXERCISES = {
    "build": f"{LESSON}/build-add",
    "debug": f"{LESSON}/debug-add",
    "review": f"{LESSON}/review-add",
    "design": f"{LESSON}/design-add",
}
HEADERS = {"X-Lab": "1"}


@pytest.fixture
def ws(tmp_path):
    workspace = Workspace.create(tmp_path / "ws")
    config.save_settings(workspace=workspace.root)
    return workspace


def client_for(course: Course) -> TestClient:
    return TestClient(create_app(course), base_url="http://127.0.0.1", follow_redirects=False)


@pytest.fixture
def client_for_course(ws):
    return client_for(load_course(FIXTURE))


def open_exercise(client, exercise_id):
    response = client.post("/api/open", json={"id": exercise_id}, headers=HEADERS)
    assert response.status_code == 200


def panel(page: str) -> str:
    return page.split('<section class="exercise-card ex-panel"')[1].split("</section>")[0]


# Before the files exist


@pytest.mark.parametrize("kind", EXERCISES)
def test_brief_page_before_files_exist(client_for_course, kind):
    page = client_for_course.get(f"/exercise/{EXERCISES[kind]}").text
    assert 'class="wb-page exercise-page"' in page
    assert "data-needs-open" in page
    assert f'<span class="kind">{kind.capitalize()}</span>, <span>' in page
    assert 'class="exercise-card ex-panel"' in page and 'class="exercise-frame"' in page
    assert "Create the files" in panel(page) and "Copy path" not in page


@pytest.mark.parametrize("kind", EXERCISES)
def test_sidebar_marks_the_current_exercise(client_for_course, kind):
    page = client_for_course.get(f"/exercise/{EXERCISES[kind]}").text
    sidebar = page.split('id="lesson-sidebar"')[1].split("</aside>")[0]
    current = f'href="/exercise/{EXERCISES[kind]}"'
    assert sidebar.count('aria-current="true"') == 2  # lesson row and current exercise
    assert f'class="toc-part-link is-active" {current} aria-current="true"' in sidebar
    assert "data-sidebar-toggle" in page and "data-lesson-shell" in page


def test_checks_and_hints_stay_in_the_panel(client_for_course):
    page = client_for_course.get(f"/exercise/{EXERCISES['build']}").text
    work = panel(page)
    assert "data-check" in work and 'class="result"' in work
    assert 'class="hints"' in work and "data-hint" in work
    assert page.count('<li hidden tabindex="-1">') == 3


# After the files exist


@pytest.mark.parametrize("kind", ["build", "debug"])
def test_build_and_debug_pages_after_files_exist(client_for_course, kind):
    client = client_for_course
    open_exercise(client, EXERCISES[kind])
    page = client.get(f"/exercise/{EXERCISES[kind]}").text
    work = panel(page)
    assert "data-needs-open" not in page
    assert "Copy path" in work and "data-copy" in work
    assert "data-check" in work
    assert "Create the files" not in work
    assert 'id="findings"' not in page and 'id="design"' not in page


def test_review_page_after_files_exist(client_for_course):
    client = client_for_course
    open_exercise(client, EXERCISES["review"])
    page = client.get(f"/exercise/{EXERCISES['review']}").text
    assert 'class="ex-below ex-review"' in page
    assert 'data-line="1"' in page and 'data-file="calc.py"' in page
    assert 'aria-label="Add finding on calc.py line 1"' in page
    assert 'id="findings"' in page and 'id="no-findings"' in page
    assert 'id="file-error"' in page and 'id="state"' in page
    assert 'class="ex-below ex-design"' not in page


def test_design_page_after_files_exist(client_for_course):
    client = client_for_course
    open_exercise(client, EXERCISES["design"])
    page = client.get(f"/exercise/{EXERCISES['design']}").text
    assert 'class="ex-below ex-design"' in page
    assert '<textarea id="design"' in page and 'id="words"' in page
    assert "data-save" in page and 'id="grading"' in page and 'id="criteria"' in page
    assert "Model answer" in page and 'class="ex-below ex-review"' not in page


def test_failed_and_passed_result_hooks_exist(client_for_course):
    # app.js writes these classes; the page must keep the boxes that receive them.
    client = client_for_course
    page = client.get(f"/exercise/{EXERCISES['build']}").text
    assert 'role="status"' in panel(page)
    assert 'id="check-error"' in page


# Static site


@pytest.fixture
def static_pages(tmp_path):
    out = tmp_path / "site"
    build(load_course(FIXTURE), out, "/repo")
    return out


@pytest.mark.parametrize("kind", EXERCISES)
def test_static_panel_shows_the_two_commands(static_pages, kind):
    page = (static_pages / "exercise" / EXERCISES[kind] / "index.html").read_text()
    work = panel(page)
    short = EXERCISES[kind].rsplit("/", 1)[1]
    assert f"lab open {short}" in work
    assert f"lab check {short}" in work
    assert "Checks need AI Labs on your machine." in work
    assert "This site runs no code" not in page
    assert "data-check" not in page and "Create the files" not in work
    assert "Mark as done" in work


def test_short_exercise_id_falls_back_on_collisions():
    from dataclasses import replace

    from ailabs.web.server import _short_exercise_id

    course = load_course(FIXTURE)
    ex1 = course.exercises[0]
    assert _short_exercise_id(course, ex1) == ex1.id.rsplit("/", 1)[1]
    # Duplicate slug in a second lesson forces "<lesson>/<slug>".
    dup = replace(ex1, id="demo/02-other/build-add")
    track2 = replace(course.tracks[0], lessons=[replace(course.lessons[0], exercises=[ex1, dup])])
    colliding = Course([track2])
    assert _short_exercise_id(colliding, ex1) == "01-adding/build-add"
    assert _short_exercise_id(colliding, dup) == "02-other/build-add"


def test_hints_render_inline_code(tmp_path):
    from dataclasses import replace

    course = load_course(FIXTURE)
    lesson = course.lessons[0]
    ex = replace(lesson.exercises[0], hints=["Call `add(1, 2)` first."])
    track = replace(
        course.tracks[0], lessons=[replace(lesson, exercises=[ex, *lesson.exercises[1:]])]
    )
    out = tmp_path / "site"
    build(Course([track]), out)
    page = (out / "exercise" / ex.id / "index.html").read_text()
    assert "<code>add(1, 2)</code>" in page


def test_static_single_starter_file_is_not_folded(static_pages):
    page = (static_pages / "exercise" / EXERCISES["build"] / "index.html").read_text()
    assert '<details class="starter-file"' not in page
    assert "<figcaption><code>calc.py</code></figcaption>" in page


def test_static_starter_files_fold_when_there_are_several(tmp_path):
    copy = tmp_path / "course"
    shutil.copytree(FIXTURE, copy)
    starter = copy / LESSON / "exercises" / "build-add" / "starter"
    (starter / "extra.py").write_text("x = 1\n")
    out = tmp_path / "site"
    build(load_course(copy), out, "/repo")
    page = (out / "exercise" / EXERCISES["build"] / "index.html").read_text()
    assert page.count('<details class="starter-file">') == 2
    assert "<summary><code>extra.py</code></summary>" in page
    assert "<figcaption><code>calc.py</code></figcaption>" not in page


def test_static_review_code_has_line_numbers(static_pages):
    page = (static_pages / "exercise" / EXERCISES["review"] / "index.html").read_text()
    assert '<span class="num" aria-hidden="true">1</span>' in page
    assert "data-line" not in page and "ex-review" not in page
