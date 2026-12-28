import re
from pathlib import Path

from ailabs.course import load_course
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
