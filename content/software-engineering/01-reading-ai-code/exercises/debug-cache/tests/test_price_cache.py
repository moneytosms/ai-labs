import httpx
import pytest
from price_cache import PriceCache

SHOP_PRICES = {"leeds": 1250, "york": 1400}


class Supplier:
    """A fake supplier. Counts calls, and can be told to fail."""

    def __init__(self):
        self.calls = 0
        self.status = 200
        self.raise_error = False
        self.prices = dict(SHOP_PRICES)

    def handle(self, request):
        self.calls += 1
        if self.raise_error:
            raise httpx.ConnectTimeout("supplier is not answering", request=request)
        if self.status != 200:
            return httpx.Response(self.status, json={"error": "try again later"})
        sku = request.url.path.rsplit("/", 1)[-1]
        cents = self.prices[request.url.params["shop"]]
        body = {"sku": sku, "unit_cents": cents, "breaks": [{"min_qty": 10, "unit_cents": 1100}]}
        return httpx.Response(200, json=body)


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


@pytest.fixture
def supplier():
    return Supplier()


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def cache(supplier, clock):
    transport = httpx.MockTransport(supplier.handle)
    with httpx.Client(transport=transport, base_url="https://supplier.test") as client:
        yield PriceCache(client, clock=clock)


def test_a_repeat_lookup_does_not_call_the_supplier(cache, supplier):
    assert cache.get("BRK-01", "leeds") == cache.get("BRK-01", "leeds")
    assert supplier.calls == 1, "A second lookup moments later should come from the cache."


def test_each_shop_gets_its_own_price(cache):
    cache.get("BRK-01", "leeds")
    got = cache.get("BRK-01", "york")["unit_cents"]
    assert got == 1400, f"York was quoted {got}. Which arguments change the answer?"


@pytest.mark.parametrize("warm", [False, True], ids=["first lookup", "cached lookup"])
def test_a_caller_cannot_change_what_others_see(cache, warm):
    if warm:
        cache.get("BRK-01", "leeds")
    quote = cache.get("BRK-01", "leeds")
    quote["unit_cents"] = 0
    quote["breaks"][0]["unit_cents"] = 0
    later = cache.get("BRK-01", "leeds")
    assert later["unit_cents"] == 1250, (
        "One caller edited its quote and the next caller got the edit. Who else holds that object?"
    )
    assert later["breaks"][0]["unit_cents"] == 1100, (
        "A nested value changed for other callers. A shallow copy still shares what is inside."
    )


@pytest.mark.parametrize("status", [404, 429, 503])
def test_an_error_response_raises_and_is_not_cached(cache, supplier, status):
    supplier.status = status
    with pytest.raises(httpx.HTTPStatusError):
        cache.get("BRK-01", "leeds")
    supplier.status = 200
    got = cache.get("BRK-01", "leeds")
    assert got.get("unit_cents") == 1250, f"The supplier recovered, but the cache still says {got}."


def test_a_timeout_raises_and_the_next_call_tries_again(cache, supplier):
    supplier.raise_error = True
    with pytest.raises(httpx.ConnectTimeout):
        cache.get("BRK-01", "leeds")
    supplier.raise_error = False
    assert cache.get("BRK-01", "leeds")["unit_cents"] == 1250


def test_a_price_is_reused_within_five_minutes(cache, supplier, clock):
    cache.get("BRK-01", "leeds")
    clock.now += 299
    cache.get("BRK-01", "leeds")
    assert supplier.calls == 1, "299 seconds later the price is still fresh."


def test_a_price_is_stale_at_exactly_five_minutes(cache, supplier, clock):
    cache.get("BRK-01", "leeds")
    clock.now += 300
    cache.get("BRK-01", "leeds")
    assert supplier.calls == 2, "At exactly 300 seconds the price is stale. Check the comparison."


def test_a_price_is_fetched_again_after_five_minutes(cache, supplier, clock):
    cache.get("BRK-01", "leeds")
    supplier.prices["leeds"] = 1300
    clock.now += 301
    got = cache.get("BRK-01", "leeds")["unit_cents"]
    assert got == 1300, f"Still quoting {got} after 301 seconds. What unit does the clock return?"
