import httpx
import pytest
from screen import stock_message


def screen(answer):
    client = httpx.Client(base_url="https://stock.test", transport=httpx.MockTransport(answer))
    return stock_message(client, "inner-tube", "test-key")


@pytest.mark.parametrize(("count", "message"), [(14, "14 in stock"), (0, "Out of stock")])
def test_good_replies(count, message):
    assert screen(lambda request: httpx.Response(200, json={"in_stock": count})) == message


@pytest.mark.parametrize("status", [400, 401, 404])
def test_we_asked_wrong(status):
    got = screen(lambda request: httpx.Response(status, json={"error": "no"}))
    assert got == f"We asked wrong (error {status})", (
        f"A {status} reply carries no count. Say our request was refused."
    )


@pytest.mark.parametrize("status", [500, 503])
def test_they_broke(status):
    page = "<html><body>Something went wrong</body></html>"
    got = screen(lambda request: httpx.Response(status, text=page))
    assert got == f"Stock service is broken (error {status})", (
        f"A {status} reply means the service failed. It says nothing about the shelf."
    )


@pytest.mark.parametrize("error", [httpx.ReadTimeout, httpx.ConnectError])
def test_no_reply_at_all(error):
    def fail(request):
        raise error("nothing came back", request=request)

    assert screen(fail) == "No answer from the stock service", (
        f"{error.__name__}: no reply arrived, so we do not know the count. Do not show one."
    )
