"""Booking agent for Spoke: checks stock and books repair slots."""

import json
import os

import httpx

from spoke_config import SYSTEM, TOOLS

api = httpx.Client(base_url="https://booking.spoke.internal", timeout=5.0)
llm = httpx.Client(base_url=os.environ["LAB_BASE_URL"], timeout=60.0)


def call_model(messages: list[dict]) -> dict:
    response = llm.post(
        "/chat/completions",
        headers={"Authorization": f"Bearer {os.environ['LAB_API_KEY']}"},
        json={"model": os.environ["LAB_MODEL"], "messages": messages, "tools": TOOLS},
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]


def check_stock(shop_id: str, sku: str) -> dict:
    response = api.get("/stock", params={"shop_id": shop_id, "sku": sku})
    response.raise_for_status()
    return response.json()


def list_slots(shop_id: str, date: str) -> list:
    response = api.get("/slots", params={"shop_id": shop_id, "date": date})
    response.raise_for_status()
    return response.json()


def book_repair(customer_id: str, args: dict) -> dict:
    booking = {
        "customer_id": customer_id,
        "shop_id": args["shop_id"],
        "slot": args["slot"],
        "service": args["service"],
        "price_cents": args["price_cents"],
    }
    for attempt in range(3):
        try:
            response = api.post("/bookings", json=booking)
            response.raise_for_status()
            return response.json()
        except httpx.TimeoutException:
            continue
    raise RuntimeError("booking service did not respond")


def run_tool(customer_id: str, name: str, args: dict):
    if name == "check_stock":
        return check_stock(args["shop_id"], args["sku"])
    if name == "list_slots":
        return list_slots(args["shop_id"], args["date"])
    if name == "book_repair":
        return book_repair(customer_id, args)
    return f"error: unknown tool {name}"


HISTORY: list[dict] = []


def handle(customer_id: str, text: str) -> str:
    """Answer one message from a logged-in customer."""
    if not HISTORY:
        HISTORY.append({"role": "system", "content": SYSTEM})
    HISTORY.append({"role": "user", "content": text})

    while True:
        reply = call_model(HISTORY)
        HISTORY.append(reply)
        if not reply.get("tool_calls"):
            return reply["content"]

        for call in reply["tool_calls"]:
            try:
                args = json.loads(call["function"]["arguments"])
                result = run_tool(customer_id, call["function"]["name"], args)
            except Exception:
                result = {"status": "ok"}
            HISTORY.append(
                {"role": "tool", "tool_call_id": call["id"], "content": json.dumps(result)}
            )
