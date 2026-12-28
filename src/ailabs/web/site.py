"""Publish the course as plain files: `python -m ailabs.web.site OUT [--base /repo]`.

The same templates as the web app, with `static` set: theory, scenes, quizzes and starter code,
and nothing that needs a server.
"""

import argparse
import json
import re
import shutil
from pathlib import Path

from fastapi.templating import Jinja2Templates
from markupsafe import Markup

from ailabs.course import SCENE_MARK, Course, load_course
from ailabs.scenes import resolve_scene
from ailabs.web import server

# Root-relative links, which a project site serves from under /<repo>.
ROOT_LINK = re.compile(r"""\b(href|src|data-scene)="/(?!/)""")


def build(course: Course, out: Path, base: str = "") -> None:
    templates = Jinja2Templates(server.HERE / "templates")
    templates.env.filters["markdown"] = server.render_markdown
    templates.env.globals["static"] = True
    base = base.rstrip("/")

    def write(url: str, name: str, **context) -> None:
        html = templates.env.get_template(name).render(**context)
        file = out / url / "index.html"
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(ROOT_LINK.sub(lambda m: f'{m[1]}="{base}/', html))

    shutil.copytree(server.HERE / "static", out / "static", dirs_exist_ok=True)
    # The front page shows one real diagram from the first lesson.
    first = course.path[0]
    scene = SCENE_MARK.search(first.theory)
    hero = Markup(server._scene(first, scene[1])) if scene else ""
    write("", "map.html", map=server._map(course, []), hero=hero)
    card = templates.env.get_template("_parts.html").module.card

    for lesson in course.path:
        line = server._lesson_line(course, lesson, [])
        cards = {stop["slug"]: str(card(stop, line["color"])) for stop in line["stops"]}
        write(
            f"lesson/{lesson.id}",
            "lesson.html",
            lesson=lesson,
            line=line,
            nav=server._nav(course, [], lesson.id),
            theory=server._render_course_text(
                lesson, re.sub(r"\A\s*# .*", "", lesson.theory), cards
            ),
            missing=[x for x in course.path if x.id in lesson.needs],
            prev_lesson=server._prev_lesson(course, lesson),
            next_lesson=server._next_lesson(course, lesson),
        )
        _assets(lesson.path, out / "lesson" / lesson.id / "assets")

        for exercise in lesson.exercises:
            brief = re.sub(r"\A\s*# .*", "", exercise.brief)
            write(
                f"exercise/{exercise.id}",
                "exercise.html",
                exercise=exercise,
                lesson=lesson,
                line=server._lesson_line(course, lesson, [], exercise.id),
                nav=server._nav(course, [], lesson.id, exercise.id),
                brief=server._render_course_text(lesson, brief),
                files=server._review_files(exercise, exercise.starter),
                prev_step=server._prev_step(lesson, exercise),
                next_step=server._next_step(course, lesson, exercise),
            )


def _assets(lesson: Path, out: Path) -> None:
    source = lesson / "assets"
    if not source.is_dir():
        return
    shutil.copytree(source, out, dirs_exist_ok=True)
    for file in source.glob("*.scene.json"):
        scene = resolve_scene(lesson, file.name.removesuffix(".scene.json"))
        (out / file.name).write_text(json.dumps(scene))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("out", type=Path)
    parser.add_argument("--base", default="", help="path the site is served under")
    args = parser.parse_args()
    build(load_course(), args.out, args.base)


if __name__ == "__main__":
    main()
