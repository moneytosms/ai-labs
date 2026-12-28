Ask the stock service how many of a part are on the shelf.

In `stock.py`, write `ask_stock(client, part, api_key)`. The `client` is an `httpx.Client` that already knows the service's address.

The request the service expects:

| | |
|---|---|
| method | `GET` |
| path | `/stock` |
| query | `part`, for example `?part=inner-tube` |
| header | `Authorization: Bearer <the api key>` |
| time limit | `timeout=2` on the `client.get` call |

A successful reply looks like `{"part": "inner-tube", "in_stock": 14}`. Return the `14`.

If the reply is not a success, **raise an error**. Never make up a number. `reply.raise_for_status()` does the raising for you, as the theory explains.

The tests use a pretend service, so nothing leaves your computer. When the check passes, `lab run ask-stock` (or `python main.py`) starts a tiny stock service on your own computer and sends it your real request.
