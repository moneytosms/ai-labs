import httpx


def fetch_count(client: httpx.Client, part: str, api_key: str):
    try:
        reply = client.get(
            "/stock",
            params={"part": part},
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=2,
        )
        return reply.json().get("in_stock")
    except Exception:
        return 0


def stock_message(client: httpx.Client, part: str, api_key: str) -> str:
    """The line the front desk screen shows for one part."""
    count = fetch_count(client, part, api_key)
    if count == 0:
        return "Out of stock"
    return f"{count} in stock"
