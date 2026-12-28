import httpx


def ask_stock(client: httpx.Client, part: str, api_key: str) -> int:
    """How many of `part` the stock service has. Raises if the service does not say."""
    raise NotImplementedError
