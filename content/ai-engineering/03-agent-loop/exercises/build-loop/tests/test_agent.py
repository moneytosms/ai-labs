import copy
import json

import pytest
from agent import StepLimitError, run_agent


def call(call_id, name, arguments="{}"):
    return {"id": call_id, "type": "function", "function": {"name": name, "arguments": arguments}}


def asks(*calls):
    return {"role": "assistant", "content": None, "tool_calls": list(calls)}


def says(text):
    return {"role": "assistant", "content": text}


class Script:
    """A fake model that replays replies and records what it was sent."""

    def __init__(self, *replies, forever=None):
        self.replies, self.forever, self.seen = list(replies), forever, []

    def __call__(self, messages):
        self.seen.append(copy.deepcopy(messages))
        if self.replies:
            return self.replies.pop(0)
        assert self.forever and len(self.seen) <= 50, "the model was called more times than expected"
        return copy.deepcopy(self.forever)


def results(messages):
    return {m["tool_call_id"]: m["content"] for m in messages if m.get("role") == "tool"}


def start():
    return [{"role": "user", "content": "hi"}]


def test_text_answer_ends_the_loop():
    messages = start()
    assert run_agent(Script(says("Hello")), {}, messages) == "Hello"
    assert messages == [*start(), says("Hello")], "append the model's reply to the history"


@pytest.mark.parametrize("empty", [None, []])
def test_empty_tool_calls_is_an_answer(empty):
    reply = {"role": "assistant", "content": "Done", "tool_calls": empty}
    assert run_agent(Script(reply), {}, start()) == "Done"


def test_runs_a_tool_and_sends_the_result_back():
    model = Script(asks(call("c1", "stock", '{"sku": "X"}')), says("4 left"))
    answer = run_agent(model, {"stock": lambda sku: {"sku": sku, "count": 4}}, start())
    assert answer == "4 left"
    second = model.seen[1]
    assert [m["role"] for m in second] == ["user", "assistant", "tool"], (
        "the assistant message with the calls must come before the results"
    )
    assert json.loads(second[2]["content"]) == {"sku": "X", "count": 4}, "encode results as JSON"


def test_string_results_are_not_encoded_again():
    messages = start()
    run_agent(Script(asks(call("c1", "t")), says("ok")), {"t": lambda: "booked"}, messages)
    assert results(messages) == {"c1": "booked"}


def test_every_call_in_a_turn_gets_one_result():
    model = Script(
        asks(call("a", "echo", '{"x": 1}'), call("b", "echo", '{"x": 2}')), says("done")
    )
    messages = start()
    run_agent(model, {"echo": lambda x: x}, messages)
    sent = [m["tool_call_id"] for m in model.seen[1] if m["role"] == "tool"]
    assert sent == ["a", "b"], "one result per call id, in order, before the next model call"
    assert results(messages) == {"a": "1", "b": "2"}


@pytest.mark.parametrize(
    ("bad", "mention"),
    [
        (call("c1", "refund_everyone"), "refund_everyone"),
        (call("c1", "echo", '{"x": '), "argument"),
        (call("c1", "echo", "[1, 2]"), "argument"),
        (call("c1", "echo", None), "argument"),
        ({"id": "c1", "type": "function", "function": {"name": "echo"}}, "argument"),
        (call("c1", "echo", '{"nope": 1}'), "nope"),
        (call("c1", "broken"), "no slot at 09:00"),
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
def test_problems_become_results_the_model_can_read(bad, mention):
    def broken():
        raise RuntimeError("no slot at 09:00")

    model = Script(asks(bad, call("c2", "echo", '{"x": 7}')), says("sorry"))
    messages = start()
    answer = run_agent(model, {"echo": lambda x: x, "broken": broken}, messages)
    assert answer == "sorry", "the loop should carry on so the model can recover"
    got = results(messages)
    assert got["c1"].startswith("error:"), f"expected an error result, got {got['c1']!r}"
    assert mention.lower() in got["c1"].lower(), f"tell the model what was wrong: {mention}"
    assert got["c2"] == "7", "one bad call must not stop the others"


def test_answer_on_the_last_allowed_step_is_fine():
    model = Script(asks(call("c1", "t")), says("ok"))
    assert run_agent(model, {"t": lambda: "x"}, start(), max_steps=2) == "ok"


def test_step_limit_stops_the_loop_without_running_the_last_tools():
    ran = []
    model = Script(forever=asks(call("c", "book")))
    messages = start()
    with pytest.raises(StepLimitError):
        run_agent(model, {"book": lambda: ran.append(1) or "ok"}, messages, max_steps=3)
    assert len(model.seen) == 3, "max_steps is the number of model calls"
    assert len(ran) == 2, "do not run tools whose result the model will never see"
    tool_messages = [m for m in messages if m.get("role") == "tool"]
    assert len(tool_messages) == 3, "the last call id still needs a result"
    assert tool_messages[-1]["content"].startswith("error:")
