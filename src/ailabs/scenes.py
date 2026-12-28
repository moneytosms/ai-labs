"""Scenes: hand-drawn diagrams, still or played step by step. See "Scenes" in Spec.md."""

import json
import sys
import xml.etree.ElementTree as ET
from math import hypot
from pathlib import Path

SHAPES = (
    *("box", "ellipse", "diamond", "cylinder", "note", "text"),
    *("person", "cloud", "document", "frame", "meter", "icon"),
)
# The shared library, one file each in web/static/icons/. A lesson can add its own.
ICONS = (
    *("bike", "wheel", "chain", "brake", "wrench", "toolbox", "shop", "bike-stand"),
    *("mechanic", "customer", "clerk", "manager", "crowd", "attacker"),
    *("robot", "brain", "tokens", "prompt", "chat", "speech", "tool-call", "vectors"),
    *("laptop", "phone", "browser", "server", "server-rack", "database", "api", "cable"),
    *("book", "page", "pages-stack", "receipt", "spreadsheet", "envelope", "inbox", "package"),
    *("calendar", "clock", "hourglass", "stopwatch", "coins", "wallet", "price-tag"),
    *("magnifier", "funnel", "scale", "ruler", "checklist", "chart-up", "chart-down", "target"),
    *("key", "lock", "shield", "stamp", "gate", "bug", "fire", "warning", "tick", "cross"),
    *("queue", "breaker-closed", "breaker-open", "loop-arrow", "dice", "gear", "rocket", "flag"),
)
ICON_DIR = Path(__file__).parent / "web" / "static" / "icons"
COLORS = ("ink", "blue", "green", "red", "orange", "teal")
CHAR_WIDTH, LINE_HEIGHT, PADDING = 10, 24, 12
MAX_WIDTH, MAX_HEIGHT = 900, 560


def load_scene(lesson_path: Path, name: str) -> dict:
    return json.loads((lesson_path / "assets" / f"{name}.scene.json").read_text())


def resolve_scene(lesson_path: Path, name: str) -> dict:
    """The scene plus its artwork in "icons": {name: [{"d": path data, "fill": bool}]}.

    This is what the browser gets, so it never has to look up files.
    """
    scene = load_scene(lesson_path, name)
    names = {n["icon"] for n in scene["nodes"] if n["shape"] == "icon"}
    return scene | {"icons": {n: read_icon(icon_file(lesson_path, n)) for n in sorted(names)}}


def icon_file(lesson_path: Path, name: str) -> Path:
    own = lesson_path / "assets" / "icons" / f"{name}.svg"
    return own if own.is_file() else ICON_DIR / f"{name}.svg"


def read_icon(file: Path) -> list[dict]:
    """The paths of an icon, back to front. Raises ValueError if it breaks the rules in Spec.md."""
    try:
        svg = ET.fromstring(file.read_text())
    except ET.ParseError as e:
        raise ValueError(f"{file.name}: {e}") from e
    paths = [p for p in svg if p.tag.endswith("}path") or p.tag == "path"]
    if svg.get("viewBox") != "0 0 100 100" or not paths or len(paths) != len(list(svg.iter())) - 1:
        raise ValueError(f"{file.name}: needs viewBox 0 0 100 100 and only <path> elements")
    return [{"d": p.attrib["d"], "fill": p.get("fill", "none") != "none"} for p in paths]


def icon_problems(scene: dict, lesson_path: Path) -> list[str]:
    problems = []
    for name in sorted({n.get("icon", "") for n in scene["nodes"] if n["shape"] == "icon"}):
        file = icon_file(lesson_path, name)
        if file.is_file():
            try:
                read_icon(file)
            except (ValueError, KeyError) as e:
                problems.append(str(e))
        elif name not in ICONS:
            problems.append(f"no icon {name!r} in the library or in assets/icons/")
    return problems


def edge_points(edge: dict, nodes: dict[str, dict], count: int = 40) -> list[tuple[float, float]]:
    """Points along an edge, center to center. The browser draws this same curve."""
    (x1, y1), (x2, y2) = _center(nodes[edge["from"]]), _center(nodes[edge["to"]])
    length = hypot(x2 - x1, y2 - y1) or 1
    bend = edge.get("bend", 0)
    cx = (x1 + x2) / 2 + bend * (y2 - y1) / length
    cy = (y1 + y2) / 2 - bend * (x2 - x1) / length
    points = []
    for i in range(count + 1):
        t = i / count
        a, b, c = (1 - t) ** 2, 2 * t * (1 - t), t**2
        points.append((a * x1 + b * cx + c * x2, a * y1 + b * cy + c * y2))
    return points


def scene_problems(scene: dict) -> list[str]:
    """Mistakes that would make a scene break or look wrong. Empty means fine."""
    try:
        return _problems(scene)
    except (KeyError, TypeError) as e:
        return [f"missing or malformed field: {e}"]


def _problems(scene: dict) -> list[str]:
    problems = []
    width, height = scene["width"], scene["height"]
    node_list, edges, steps = scene["nodes"], scene.get("edges", []), scene.get("steps", [])
    nodes = {n["id"]: n for n in node_list}
    ids = [n["id"] for n in node_list] + [e["id"] for e in edges]
    if not scene["title"]:
        problems.append("needs a title")
    if width > MAX_WIDTH or height > MAX_HEIGHT:
        problems.append(f"larger than {MAX_WIDTH}x{MAX_HEIGHT}")
    if len(set(ids)) != len(ids):
        problems.append("node and edge ids must be unique")

    for n in node_list:
        if n["shape"] not in SHAPES:
            problems.append(f"{n['id']}: unknown shape {n['shape']!r}")
        if n.get("color", "ink") not in COLORS:
            problems.append(f"{n['id']}: unknown color {n['color']!r}")
        if n["shape"] == "meter" and not 0 <= n["value"] <= 1:
            problems.append(f"{n['id']}: value must be from 0 to 1")
        if n["x"] < 0 or n["y"] < 0 or n["x"] + n["w"] > width or n["y"] + n["h"] > height:
            problems.append(f"{n['id']}: outside the canvas")
        labels = [n["label"]] + [
            s["label"][n["id"]] for s in steps if n["id"] in s.get("label", {})
        ]
        problems += [f"{n['id']}: {p}" for label in labels for p in _label_problems(n, label)]
    for i, a in enumerate(node_list):
        for b in node_list[i + 1 :]:
            if _overlap(a, b) and not (_holds(a, b) or _holds(b, a)):
                problems.append(f"{a['id']} and {b['id']} overlap")

    for e in edges:
        if e["from"] not in nodes or e["to"] not in nodes:
            problems.append(f"{e['id']}: connects an unknown node")
            continue
        for n in node_list:
            if n["shape"] == "frame" or n["id"] in (e["from"], e["to"]):
                continue
            if any(_inside(n, x, y) for x, y in edge_points(e, nodes)):
                problems.append(f"{e['id']} runs through {n['id']}: move it or set bend")

    if "steps" not in scene:
        if not 0 < len(scene["caption"]) <= 180:
            problems.append("caption needs 1 to 180 characters")
    elif not 3 <= len(steps) <= 8:
        problems.append("needs 3 to 8 steps")
    edge_ids = {e["id"] for e in edges}
    for i, step in enumerate(steps, 1):
        if not 0 < len(step["say"]) <= 180:
            problems.append(f"step {i}: say needs 1 to 180 characters")
        used = [*step.get("show", []), *step.get("highlight", []), *step.get("label", {})]
        problems += [f"step {i}: unknown id {x!r}" for x in used if x not in ids]
        problems += [
            f"step {i}: {x!r} is no edge" for x in step.get("flow", []) if x not in edge_ids
        ]
    return problems


def _label_problems(node: dict, label: str) -> list[str]:
    # Text has less room inside sloped shapes, and sits below a person's head.
    room = {"diamond": 0.55, "ellipse": 0.75, "cloud": 0.7}.get(node["shape"], 1.0)
    if node["shape"] == "icon" and node["h"] < 60 + LINE_HEIGHT * len(label.split("\n")):
        return ["an icon needs h of at least 60 plus 24 per label line"]
    if node["shape"] == "person" and node["h"] < 90:
        return ["a person needs h of at least 90"]
    lines = label.split("\n")
    wide = max(len(line) for line in lines) * CHAR_WIDTH + PADDING > node["w"] * room
    tall = len(lines) * LINE_HEIGHT + PADDING > node["h"] * room
    return [f"label {label!r} does not fit"] if wide or tall else []


def _center(n: dict) -> tuple[float, float]:
    return n["x"] + n["w"] / 2, n["y"] + n["h"] / 2


def _inside(n: dict, x: float, y: float) -> bool:
    return n["x"] < x < n["x"] + n["w"] and n["y"] < y < n["y"] + n["h"]


def _holds(frame: dict, n: dict) -> bool:
    """n sits fully inside a frame, below its label."""
    return (
        frame["shape"] == "frame"
        and frame["x"] <= n["x"]
        and n["x"] + n["w"] <= frame["x"] + frame["w"]
        and frame["y"] + LINE_HEIGHT + PADDING <= n["y"]
        and n["y"] + n["h"] <= frame["y"] + frame["h"]
    )


def _overlap(a: dict, b: dict) -> bool:
    return (
        a["x"] < b["x"] + b["w"]
        and b["x"] < a["x"] + a["w"]
        and a["y"] < b["y"] + b["h"]
        and b["y"] < a["y"] + a["h"]
    )


if __name__ == "__main__":  # python -m ailabs.scenes <lesson folder> <scene name>
    json.dump(resolve_scene(Path(sys.argv[1]), sys.argv[2]), sys.stdout)
