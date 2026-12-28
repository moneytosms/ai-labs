"""Run your loop against a real model: lab run build-loop"""

import os

import httpx
from agent import run_agent

STOCK = {"CHAIN-10": 4, "TUBE-700C": 0}


def check_stock(sku: str) -> dict:
    return {"sku": sku, "in_stock": STOCK.get(sku, 0)}


def book_repair(slot: str, bike: str) -> str:
    return f"booked {bike} at {slot}"


def _tool(name: str, description: str, *params: str) -> dict:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": {p: {"type": "string"} for p in params},
                "required": list(params),
            },
        },
    }


TOOLS = [
    _tool("check_stock", "Stock count for a part. SKUs: CHAIN-10, TUBE-700C.", "sku"),
    _tool("book_repair", "Book a repair slot, for example tomorrow 09:00.", "slot", "bike"),
]


def model(messages: list) -> dict:
    key = os.environ.get("LAB_API_KEY", "")
    response = httpx.post(
        os.environ["LAB_BASE_URL"].rstrip("/") + "/chat/completions",
        headers={"Authorization": f"Bearer {key}"} if key else {},
        json={"model": os.environ["LAB_MODEL"], "messages": messages, "tools": TOOLS},
        timeout=60,
    )
    response.raise_for_status()
    message = response.json()["choices"][0]["message"]
    print("model:", message.get("tool_calls") or message.get("content"))
    return message


if __name__ == "__main__":
    question = "Do we have a CHAIN-10? If so, book the Kona in for tomorrow 09:00."
    tools = {"check_stock": check_stock, "book_repair": book_repair}
    print(run_agent(model, tools, [{"role": "user", "content": question}], max_steps=6))
