"""Part prices from the supplier, cached so the front desk does not wait on every lookup."""

import time
from collections.abc import Callable

import httpx

TTL = 300_000  # five minutes


class PriceCache:
    def __init__(self, client: httpx.Client, clock: Callable[[], float] = time.monotonic):
        self._client = client
        self._clock = clock  # returns seconds
        self._entries: dict[str, tuple[float, dict]] = {}

    def get(self, sku: str, shop_id: str) -> dict:
        """The price of a part at a shop, for example
        {"sku": "BRK-01", "unit_cents": 1250, "breaks": [{"min_qty": 10, "unit_cents": 1100}]}
        """
        key = sku
        if key in self._entries:
            stored_at, price = self._entries[key]
            if self._clock() - stored_at < TTL:
                return price
        response = self._client.get(f"/prices/{sku}", params={"shop": shop_id})
        price = response.json()
        self._entries[key] = (self._clock(), price)
        return price
