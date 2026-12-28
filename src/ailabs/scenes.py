"""Scenes: hand-drawn diagrams that play step by step. See "Scenes" in Spec.md."""

import json
from math import hypot
from pathlib import Path

SHAPES = ("box", "ellipse", "diamond", "cylinder", "note", "text")
COLORS = ("ink", "blue", "green", "red", "orange", "teal")
CHAR_WIDTH, LINE_HEIGHT, PADDING = 10, 24, 12
MAX_WIDTH, MAX_HEIGHT = 900, 560


def load_scene(lesson_path: Path, name: str) -> dict:
    return json.loads((lesson_path / "assets" / f"{name}.scene.json").read_text())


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
    node_list, edges, steps = scene["nodes"], scene.get("edges", []), scene["steps"]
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
        if n["x"] < 0 or n["y"] < 0 or n["x"] + n["w"] > width or n["y"] + n["h"] > height:
            problems.append(f"{n['id']}: outside the canvas")
        labels = [n["label"]] + [
            s["label"][n["id"]] for s in steps if n["id"] in s.get("label", {})
        ]
        problems += [f"{n['id']}: {p}" for label in labels for p in _label_problems(n, label)]
    for i, a in enumerate(node_list):
        for b in node_list[i + 1 :]:
            if _overlap(a, b):
                problems.append(f"{a['id']} and {b['id']} overlap")

    for e in edges:
        if e["from"] not in nodes or e["to"] not in nodes:
            problems.append(f"{e['id']}: connects an unknown node")
            continue
        for n in node_list:
            if n["id"] in (e["from"], e["to"]):
                continue
            if any(_inside(n, x, y) for x, y in edge_points(e, nodes)):
                problems.append(f"{e['id']} runs through {n['id']}: move it or set bend")

    if not 3 <= len(steps) <= 8:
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
    # Text has less room inside sloped shapes.
    room = {"diamond": 0.55, "ellipse": 0.75}.get(node["shape"], 1.0)
    lines = label.split("\n")
    wide = max(len(line) for line in lines) * CHAR_WIDTH + PADDING > node["w"] * room
    tall = len(lines) * LINE_HEIGHT + PADDING > node["h"] * room
    return [f"label {label!r} does not fit"] if wide or tall else []


def _center(n: dict) -> tuple[float, float]:
    return n["x"] + n["w"] / 2, n["y"] + n["h"] / 2


def _inside(n: dict, x: float, y: float) -> bool:
    return n["x"] < x < n["x"] + n["w"] and n["y"] < y < n["y"] + n["h"]


def _overlap(a: dict, b: dict) -> bool:
    return (
        a["x"] < b["x"] + b["w"]
        and b["x"] < a["x"] + a["w"]
        and a["y"] < b["y"] + b["h"]
        and b["y"] < a["y"] + a["h"]
    )
