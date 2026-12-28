import httpx


def ask_stock(client: httpx.Client, part: str, api_key: str) -> int:
    """How many of `part` the stock service has. Raises if the service does not say."""
    reply = client.get(
        "/stock",
        params={"part": part},
        headers={"Authorization": f"Bearer {api_key}"},
        timeout=2,
    )
    reply.raise_for_status()
    return reply.json()["in_stock"]
