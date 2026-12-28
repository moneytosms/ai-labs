"""Run one tool call and describe what happened."""

import json


def run_call(tools: dict, call: dict) -> str:
    """The content for this call's result. Problems come back as "error: ..." text."""
    name = call["function"]["name"]
    if name not in tools:
        return f"error: unknown tool {name}"
    try:
        arguments = json.loads(call["function"].get("arguments"))
    except (TypeError, ValueError) as e:
        return f"error: arguments are not valid JSON: {e}"
    if not isinstance(arguments, dict):
        return "error: arguments must be a JSON object"
    try:
        result = tools[name](**arguments)
        return result if isinstance(result, str) else json.dumps(result)
    except Exception as e:
        return f"error: {type(e).__name__}: {e}"
