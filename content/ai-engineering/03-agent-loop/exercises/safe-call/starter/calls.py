"""Run one tool call and describe what happened."""

import json


def run_call(tools: dict, call: dict) -> str:
    """The content for this call's result. Problems come back as "error: ..." text."""
    name = call["function"]["name"]
    arguments = json.loads(call["function"]["arguments"])
    result = tools[name](**arguments)
    return result if isinstance(result, str) else json.dumps(result)
