import copy
import json

import pytest

from ailabs.scenes import icon_problems, load_scene, resolve_scene, scene_problems


@pytest.fixture
def scene(course):
    return load_scene(course.lesson("demo/01-adding").path, "adding")


def test_fixture_scene_is_valid(scene):
    assert scene_problems(scene) == []


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda s: s["nodes"][0].update(label="far too long for this box"), "does not fit"),
        (lambda s: s["nodes"][0].update(x=380), "overlap"),
        (lambda s: s["nodes"][0].update(x=-5), "outside"),
        (lambda s: s["steps"][0].update(show=["nope"]), "unknown id"),
        (lambda s: s["steps"][0].update(flow=["you"]), "is no edge"),
        (lambda s: s["steps"].pop(), "3 to 8 steps"),
        (lambda s: s["nodes"][0].pop("w"), "malformed"),
    ],
)
def test_mistakes_are_reported(scene, change, message):
    broken = copy.deepcopy(scene)
    change(broken)
    assert any(message in p for p in scene_problems(broken))


@pytest.mark.parametrize("name", ["parts", "budget"])
def test_stills_are_valid_and_need_a_caption(course, name):
    still = load_scene(course.lesson("demo/01-adding").path, name)
    assert scene_problems(still) == []
    del still["caption"]
    assert scene_problems(still) != []


def test_frame_must_hold_its_nodes_fully(course):
    still = load_scene(course.lesson("demo/01-adding").path, "parts")
    still["nodes"][2]["x"] = 190
    assert any("overlap" in p for p in scene_problems(still))


def test_edge_through_a_node_is_reported_until_it_bends(scene):
    middle = {"id": "mid", "shape": "box", "x": 240, "y": 70, "w": 60, "h": 50, "label": "x"}
    scene["nodes"].append(middle)
    scene["edges"] = [{"id": "ask", "from": "you", "to": "adder"}]
    scene["steps"] = [{"say": "a"}, {"say": "b"}, {"say": "c"}]
    assert any("runs through mid" in p for p in scene_problems(scene))
    scene["edges"][0]["bend"] = 160
    assert scene_problems(scene) == []


def test_lesson_icons_are_checked_and_embedded(tmp_path):
    icons = tmp_path / "assets" / "icons"
    icons.mkdir(parents=True)
    path = '<path d="M10 10 L90 90" fill="currentColor"/>'
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">{}</svg>'
    (icons / "kite.svg").write_text(svg.format(path))
    node = {"id": "k", "shape": "icon", "icon": "kite", "x": 0, "y": 0, "w": 90, "h": 90}
    scene = {"title": "t", "caption": "c", "width": 200, "height": 100}
    scene["nodes"] = [node | {"label": "Kite"}]
    (tmp_path / "assets" / "s.scene.json").write_text(json.dumps(scene))
    assert scene_problems(scene) + icon_problems(scene, tmp_path) == []
    drawn = resolve_scene(tmp_path, "s")["icons"]["kite"]
    assert drawn == [{"d": "M10 10 L90 90", "fill": True}]

    (icons / "kite.svg").write_text(svg.format("<circle r='4'/>"))
    assert "only <path>" in icon_problems(scene, tmp_path)[0]
    scene["nodes"][0]["icon"] = "nope"
    assert "no icon 'nope'" in icon_problems(scene, tmp_path)[0]
