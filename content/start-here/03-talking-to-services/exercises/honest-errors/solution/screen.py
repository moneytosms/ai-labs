import httpx


def stock_message(client: httpx.Client, part: str, api_key: str) -> str:
    """The line the front desk screen shows for one part."""
    try:
        reply = client.get(
            "/stock",
            params={"part": part},
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=2,
        )
    except httpx.TransportError:
        return "No answer from the stock service"
    if reply.status_code >= 500:
        return f"Stock service is broken (error {reply.status_code})"
    if reply.status_code >= 400:
        return f"We asked wrong (error {reply.status_code})"
    count = reply.json()["in_stock"]
    return f"{count} in stock" if count else "Out of stock"
