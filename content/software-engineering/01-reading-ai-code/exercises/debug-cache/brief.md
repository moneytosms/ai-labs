The front desk quotes part prices through `price_cache.py`. (In the code, `sku` is a part's code.)
Since an agent added caching, quotes are sometimes another shop's price, sometimes out of date by
days, and sometimes not a price at all. Its original tests only checked that a second lookup did
not call the supplier.

[[scene: cache-map]]

Fix `PriceCache`. `httpx` is the Python library it uses to call the supplier over HTTP. It must
behave like this:

- The supplier's price depends on the part **and** the shop.
- A price is reused while it is less than five minutes old. At exactly 300 seconds it is stale
  and is fetched again. `clock` returns **seconds**.
- What a caller does with the returned dict never affects what another caller gets.
- A failed supplier call raises (`httpx.HTTPStatusError` for a non-2xx status, or the
  transport error itself) and leaves nothing in the cache.

**Where to start.** Read `get` from top to bottom. Run the check before changing anything: each
failing test is named after one behaviour in the list above. Fix one, run again.

You are done when the check shows **11 passed**.
