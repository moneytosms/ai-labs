"""Run the tool the model asked for."""

import json


def answer_call(tools: dict, call: dict) -> dict:
    """Return the tool message that answers this call."""
    name = call["function"]["name"]
    arguments = json.loads(call["function"]["arguments"])
    result = tools[name](**arguments)
    return {"role": "tool", "tool_call_id": call["id"], "content": json.dumps(result)}
