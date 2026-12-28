"""Run the tool the model asked for."""

import json


def answer_call(tools: dict, call: dict) -> dict:
    """Return the tool message that answers this call."""
    name = call["function"]["name"]
    arguments = json.loads(call["function"]["arguments"])
    raise NotImplementedError(f"run {name} with {arguments} and return the message")
