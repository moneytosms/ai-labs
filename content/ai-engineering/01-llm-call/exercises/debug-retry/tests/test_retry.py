import json

import httpx
import pytest
from retry import ask

EARLIER = [{"role": "user", "content": "Hi"}, {"role": "assistant", "content": "Hello"}]
OK = httpx.Response(200, json={"choices": [{"message": {"content": "Resin pads."}}]})


def busy(status=429, retry_after=None):
    headers = {} if retry_after is None else {"Retry-After": str(retry_after)}
    return httpx.Response(status, headers=headers, json={"error": "nope"})


def run(*responses, **kwargs):
    """Call ask() against a fake server. The last response repeats forever."""
    seen, waits, history = [], [], list(EARLIER)

    def handler(request):
        seen.append(json.loads(request.content)["messages"])
        return responses[min(len(seen), len(responses)) - 1]

    client = httpx.Client(base_url="http://model/v1", transport=httpx.MockTransport(handler))
    result, error = None, None
    try:
        result = ask(client, history, "Which pads?", "test-model", sleep=waits.append, **kwargs)
    except httpx.HTTPStatusError as e:
        error = e
    return result, error, seen, waits, history


def test_success_adds_one_turn_to_history():
    result, _, seen, waits, history = run(OK)
    assert result == "Resin pads."
    assert history == [
        *EARLIER,
        {"role": "user", "content": "Which pads?"},
        {"role": "assistant", "content": "Resin pads."},
    ]
    assert (len(seen), waits) == (1, [])


def test_every_attempt_sends_the_question_once():
    result, _, seen, _, history = run(busy(), busy(503), OK)
    assert result == "Resin pads."
    for number, messages in enumerate(seen, 1):
        asked = [m["content"] for m in messages].count("Which pads?")
        assert asked == 1, f"attempt {number} sent the question {asked} times"
    assert len(history) == len(EARLIER) + 2


@pytest.mark.parametrize("status", [400, 401, 404])
def test_a_request_that_cannot_succeed_is_not_retried(status):
    _, error, seen, waits, history = run(busy(status), OK)
    assert error is not None, f"{status} should raise httpx.HTTPStatusError"
    assert (len(seen), waits) == (1, []), f"{status} means the request is wrong. Don't resend it."
    assert history == EARLIER, "a failed call must not change history"


@pytest.mark.parametrize("status", [429, 500, 502, 503, 504])
def test_temporary_errors_are_retried(status):
    result, _, seen, _, _ = run(busy(status), OK)
    assert (result, len(seen)) == ("Resin pads.", 2)


def test_waits_as_long_as_retry_after_says():
    _, _, _, waits, _ = run(busy(429, retry_after=30), busy(503, retry_after=7), OK)
    assert waits == [30, 7], f"the server said 30s then 7s, the client waited {waits}"


def test_backs_off_exponentially_without_the_header():
    _, _, _, waits, _ = run(busy(), busy(), busy(), OK)
    assert waits == [1, 2, 4]


@pytest.mark.parametrize("attempts", [2, 4])
def test_gives_up_loudly(attempts):
    result, error, seen, _, history = run(busy(503), max_attempts=attempts)
    assert error is not None, f"every attempt failed, yet ask() returned {result!r}"
    assert len(seen) == attempts
    assert history == EARLIER, "a failed call must not change history"
