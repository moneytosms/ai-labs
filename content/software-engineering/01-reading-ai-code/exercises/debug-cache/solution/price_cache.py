"""Part prices from the supplier, cached so the front desk does not wait on every lookup."""

import copy
import time
from collections.abc import Callable

import httpx

TTL_SECONDS = 5 * 60


class PriceCache:
    def __init__(self, client: httpx.Client, clock: Callable[[], float] = time.monotonic):
        self._client = client
        self._clock = clock  # returns seconds
        self._entries: dict[tuple[str, str], tuple[float, dict]] = {}

    def get(self, sku: str, shop_id: str) -> dict:
        """The price of a part at a shop, for example
        {"sku": "BRK-01", "unit_cents": 1250, "breaks": [{"min_qty": 10, "unit_cents": 1100}]}
        """
        key = (sku, shop_id)
        if key in self._entries:
            stored_at, price = self._entries[key]
            if self._clock() - stored_at < TTL_SECONDS:
                return copy.deepcopy(price)
        response = self._client.get(f"/prices/{sku}", params={"shop": shop_id})
        response.raise_for_status()
        price = response.json()
        self._entries[key] = (self._clock(), price)
        return copy.deepcopy(price)
