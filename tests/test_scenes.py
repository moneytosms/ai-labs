import copy

import pytest

from ailabs.scenes import load_scene, scene_problems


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


def test_edge_through_a_node_is_reported_until_it_bends(scene):
    middle = {"id": "mid", "shape": "box", "x": 240, "y": 70, "w": 60, "h": 50, "label": "x"}
    scene["nodes"].append(middle)
    scene["edges"] = [{"id": "ask", "from": "you", "to": "adder"}]
    scene["steps"] = [{"say": "a"}, {"say": "b"}, {"say": "c"}]
    assert any("runs through mid" in p for p in scene_problems(scene))
    scene["edges"][0]["bend"] = 160
    assert scene_problems(scene) == []
