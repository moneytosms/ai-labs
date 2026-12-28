import httpx
import pytest
from stock import ask_stock


def service(status=200, body=None, seen=None):
    """A pretend stock service. It remembers each request in `seen`."""

    def answer(request):
        if seen is not None:
            seen.append(request)
        return httpx.Response(status, json={"in_stock": 14} if body is None else body)

    return httpx.Client(base_url="https://stock.test", transport=httpx.MockTransport(answer))


def sent(part="inner-tube", key="test-key"):
    seen = []
    ask_stock(service(seen=seen), part, key)
    assert len(seen) == 1, "Send exactly one request."
    return seen[0]


def test_returns_the_count():
    got = ask_stock(service(), "inner-tube", "test-key")
    assert got == 14, "Return the number under 'in_stock' from the reply's JSON."


def test_asks_for_the_right_thing():
    request = sent(part="brake pads")
    assert request.method == "GET"
    assert request.url.path == "/stock", "The path is /stock."
    assert request.url.params.get("part") == "brake pads", (
        "Send the part as the 'part' query value, using the part you were given."
    )


def test_shows_the_key():
    request = sent(key="k-123")
    assert request.headers.get("authorization") == "Bearer k-123", (
        "Send the header 'Authorization: Bearer <key>', with the key you were given."
    )


def test_does_not_wait_forever():
    assert sent().extensions["timeout"]["read"] == 2, "Pass timeout=2 with the request."


@pytest.mark.parametrize("status", [401, 404, 500])
def test_a_refusal_is_not_a_number(status):
    # The body even has a count in it: only the status says it cannot be trusted.
    client = service(status, body={"error": "no", "in_stock": 0})
    with pytest.raises(httpx.HTTPStatusError):
        ask_stock(client, "inner-tube", "test-key")
