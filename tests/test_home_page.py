"""Markup of the home page (templates/map.html): the whiteboard look hooks and the icon slots."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ailabs import config
from ailabs.web.server import create_app
from ailabs.workspace import Workspace


@pytest.fixture
def ws(tmp_path):
    workspace = Workspace.create(tmp_path / "ws")
    config.save_settings(workspace=workspace.root)
    return workspace


@pytest.fixture
def page(course, ws):
    client = TestClient(create_app(course), base_url="http://127.0.0.1", follow_redirects=False)
    return client.get("/").text


def test_home_uses_the_whiteboard_tokens_and_its_own_sheet(page):
    assert '<body class="lesson-page home-page">' in page
    assert "/static/whiteboard.css" in page and "/static/home.css" in page


def test_every_lesson_row_is_one_link_with_an_icon_slot(course, page):
    for lesson in course.lessons:
        assert f'href="/lesson/{lesson.id}"' in page
    assert page.count('class="lesson-card') == len(course.lessons)
    assert page.count("data-icon='[") == len(course.lessons)
    assert page.count('data-name="') == len(course.lessons)
    assert 'data-color="ink"' in page
    assert 'data-color="' in page


def test_icons_are_drawn_by_the_scene_renderer_from_a_module_file(page):
    assert '<script type="module" src="/static/home.js"></script>' in page
    assert "<script>" not in page.split("<main", 1)[1]  # inline scripts are blocked by the CSP
    js = (Path(__file__).parents[1] / "src/ailabs/web/static/home.js").read_text()
    assert 'import { mountIcon } from "./scene.js";' in js
    assert (
        "mountIcon(slot, JSON.parse(slot.dataset.icon), slot.dataset.color, slot.dataset.name)"
        in js
    )


def test_start_here_is_a_marker_note_not_a_badge(page):
    assert '<span class="marker-note">Start here<svg class="marker-arrow"' in page
    assert "badge here" not in page


def test_passed_is_a_drawn_tick_with_text_for_screen_readers(course, ws):
    for exercise in course.exercises:
        ws.record("check", exercise.id, True)
    for question in course.lessons[0].quiz:
        ws.record("quiz", question.id, True)
    page = TestClient(create_app(course), base_url="http://127.0.0.1").get("/").text
    assert '<span class="badge done">Passed</span>' in page
    assert "✓" not in page


def test_status_is_plain_text_not_pills(course, ws):
    ws.record("check", course.exercises[0].id, False)
    page = TestClient(create_app(course), base_url="http://127.0.0.1").get("/").text
    assert "stat-pill" not in page and "lesson-badges" not in page
    assert '<p class="status">' in page


def test_no_run_section_on_the_local_app(page):
    assert 'id="run"' not in page and "uv tool install" not in page
