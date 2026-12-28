import json

import pytest
from calls import run_call


def call(name, arguments="{}"):
    return {"id": "c1", "type": "function", "function": {"name": name, "arguments": arguments}}


def echo(x):
    return x


def broken():
    raise RuntimeError("no slot at 09:00")


TOOLS = {"echo": echo, "broken": broken}


def run(bad):
    try:
        return run_call(TOOLS, bad)
    except Exception as e:
        pytest.fail(f"run_call let a {type(e).__name__} escape. Return an 'error:' string: {e}")


def test_good_calls_still_work():
    assert run(call("echo", '{"x": 7}')) == "7"
    assert run(call("echo", '{"x": "booked"}')) == "booked", "do not encode a string again"
    assert json.loads(run(call("echo", '{"x": {"a": 1}}'))) == {"a": 1}


@pytest.mark.parametrize(
    ("bad", "mention"),
    [
        (call("refund_everyone"), "refund_everyone"),
        (call("echo", '{"x": '), "argument"),
        (call("echo", "[1, 2]"), "argument"),
        (call("echo", None), "argument"),
        ({"id": "c1", "type": "function", "function": {"name": "echo"}}, "argument"),
        (call("echo", '{"nope": 1}'), "nope"),
        (call("broken"), "no slot at 09:00"),
    ],
    ids=[
        "unknown-tool",
        "invalid-json",
        "not-an-object",
        "null-arguments",
        "no-arguments",
        "wrong-parameter",
        "tool-raises",
    ],
)
def test_problems_become_text_the_model_can_read(bad, mention):
    got = run(bad)
    assert got.startswith("error:"), f"expected text starting with 'error:', got {got!r}"
    assert mention.lower() in got.lower(), f"tell the model what was wrong: {mention}"
