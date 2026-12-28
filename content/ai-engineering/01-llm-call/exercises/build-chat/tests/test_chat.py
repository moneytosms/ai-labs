import json

import httpx
import pytest
from chat import Conversation, TruncatedReply


def ok(text, finish="stop", prompt=10, completion=5):
    return httpx.Response(
        200,
        json={
            "choices": [
                {"message": {"role": "assistant", "content": text}, "finish_reason": finish}
            ],
            "usage": {"prompt_tokens": prompt, "completion_tokens": completion},
        },
    )


def fake(*responses, **kwargs):
    """A Conversation on a fake server, plus the request bodies the server saw."""
    seen, queue = [], list(responses)

    def handler(request):
        assert request.url.path == "/v1/chat/completions", f"posted to {request.url.path}"
        seen.append(json.loads(request.content))
        return queue.pop(0)

    client = httpx.Client(base_url="http://model/v1", transport=httpx.MockTransport(handler))
    return Conversation(client, "test-model", **kwargs), seen


def said(messages):
    return [(m["role"], m["content"]) for m in messages]


def test_returns_reply_and_sends_settings():
    chat, seen = fake(ok("Check the pads."), max_tokens=50, temperature=0.0)
    assert chat.send("The brake squeals.") == "Check the pads."
    body = seen[0]
    assert (body["model"], body["max_tokens"], body["temperature"]) == ("test-model", 50, 0.0)


def test_second_turn_resends_the_whole_history():
    chat, seen = fake(ok("Noted."), ok("Resin pads."), system="Be brief.")
    chat.send("I ride a Metro E3.")
    chat.send("Which pads?")
    assert said(seen[1]["messages"]) == [
        ("system", "Be brief."),
        ("user", "I ride a Metro E3."),
        ("assistant", "Noted."),
        ("user", "Which pads?"),
    ], "The server keeps nothing. The second request must carry the first turn."


def test_usage_adds_up_across_turns():
    chat, _ = fake(ok("a", prompt=10, completion=5), ok("b", prompt=30, completion=7))
    chat.send("one")
    chat.send("two")
    assert chat.usage == {"prompt_tokens": 40, "completion_tokens": 12}, "usage is a running total"


def test_cut_off_reply_raises_and_is_still_billed():
    chat, _ = fake(ok("Tighten to 5 Nm, but never", finish="length", prompt=20, completion=9))
    with pytest.raises(TruncatedReply):
        chat.send("Stem torque?")
    assert chat.usage == {"prompt_tokens": 20, "completion_tokens": 9}, (
        "You pay for a cut-off reply too. Count it."
    )


@pytest.mark.parametrize(
    "failure, error",
    [
        (ok("Half an ans", finish="length"), TruncatedReply),
        (httpx.Response(503, json={"error": "overloaded"}), httpx.HTTPStatusError),
    ],
    ids=["cut off", "server error"],
)
def test_failed_turn_leaves_history_unchanged(failure, error):
    chat, seen = fake(ok("Noted."), failure, ok("Resin pads."))
    chat.send("I ride a Metro E3.")
    before = list(chat.messages)
    with pytest.raises(error):
        chat.send("Which pads?")
    assert chat.messages == before, "A turn that failed never happened. Keep it out of history."
    chat.send("Which pads?")
    assert [m["content"] for m in seen[-1]["messages"]].count("Which pads?") == 1, (
        "Trying again sent the question twice."
    )


def test_reply_without_usage_still_works():
    bare = {"message": {"role": "assistant", "content": "Resin pads."}, "finish_reason": "stop"}
    chat, _ = fake(httpx.Response(200, json={"choices": [bare]}))
    try:
        reply = chat.send("Which pads?")
    except KeyError as missing:
        pytest.fail(f"Some servers send no usage. send() must not require {missing}.")
    assert reply == "Resin pads."
    assert chat.usage == {"prompt_tokens": 0, "completion_tokens": 0}
