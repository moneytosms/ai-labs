import re
import shutil
from pathlib import Path

from ailabs.course import load_course
from ailabs.web import server
from ailabs.web.site import build

FIXTURE = Path(__file__).parent / "fixtures" / "course"


def test_site_is_self_contained(tmp_path):
    course = load_course(FIXTURE)
    build(course, tmp_path, "/repo")
    pages = list(tmp_path.rglob("index.html"))
    assert len(pages) == 1 + len(course.lessons) + len(course.exercises)
    for page in pages:
        html = page.read_text()
        assert "data-check" not in html and "/api/" not in html
        for url in re.findall(r'(?:href|src|data-scene)="(/[^"#]*)', html):
            assert url.startswith("/repo/"), url
            target = tmp_path / url.removeprefix("/repo/")
            assert target.is_file() or (target / "index.html").is_file(), url


def test_changed_assets_get_a_new_path(tmp_path, monkeypatch):
    here = tmp_path / "web"
    shutil.copytree(server.HERE, here)
    monkeypatch.setattr(server, "HERE", here)
    build(load_course(FIXTURE), tmp_path / "one")
    (here / "static" / "style.css").write_text("body {}")
    build(load_course(FIXTURE), tmp_path / "two")
    css = [
        re.search(
            r'href="(/static/[^"]+/style\.css)"', (tmp_path / out / "index.html").read_text()
        )[1]
        for out in ("one", "two")
    ]
    assert css[0] != css[1]
