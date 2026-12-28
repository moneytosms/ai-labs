"""Publish the course as plain files: `python -m ailabs.web.site OUT [--base /repo]`.

The same templates as the web app, with `static` set: theory, scenes, quizzes and starter code,
and nothing that needs a server.
"""

import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path

from fastapi.templating import Jinja2Templates

from ailabs.course import Course, load_course
from ailabs.scenes import resolve_scene
from ailabs.web import server

# Root-relative links, which a project site serves from under /<repo>.
ROOT_LINK = re.compile(r"""\b(href|src|data-scene)="/(?!/)""")


def build(course: Course, out: Path, base: str = "") -> None:
    templates = Jinja2Templates(server.HERE / "templates")
    templates.env.filters["markdown"] = server.render_markdown
    templates.env.filters["inline_markdown"] = server.render_inline_markdown
    templates.env.filters["brush"] = server.brush_heading
    templates.env.globals["static"] = True
    base = base.rstrip("/")
    # Browsers cache assets across deploys. A new path per version keeps old CSS off new pages.
    static = f"static/{_version(server.HERE / 'static')}"

    def write(url: str, name: str, **context) -> None:
        html = templates.env.get_template(name).render(**context)
        file = out / url / "index.html"
        file.parent.mkdir(parents=True, exist_ok=True)
        html = html.replace('="/static/', f'="/{static}/')
        file.write_text(ROOT_LINK.sub(lambda m: f'{m[1]}="{base}/', html))

    shutil.copytree(server.HERE / "static", out / static, dirs_exist_ok=True)
    write("", "map.html", map=server._map(course, []))
    card = templates.env.get_template("_parts.html").module.card

    for lesson in course.path:
        write(
            f"lesson/{lesson.id}",
            "lesson.html",
            **server._lesson_context(course, lesson, [], card, static_mode=True),
        )
        _assets(lesson.path, out / "lesson" / lesson.id / "assets")

        for exercise in lesson.exercises:
            write(
                f"exercise/{exercise.id}",
                "exercise.html",
                **server._exercise_context(course, exercise, lesson, [], static_mode=True),
            )


def _version(folder: Path) -> str:
    digest = hashlib.sha256()
    for file in sorted(p for p in folder.rglob("*") if p.is_file()):
        digest.update(file.relative_to(folder).as_posix().encode() + file.read_bytes())
    return digest.hexdigest()[:10]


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
