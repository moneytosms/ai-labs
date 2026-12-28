"""Spoke's tool-calling loop."""

import json


class StepLimitError(Exception):
    """The model was still asking for tools after max_steps calls."""


def run_agent(model, tools: dict, messages: list, max_steps: int = 8) -> str:
    """Run the model until it answers in text. Appends to messages. See the brief."""
    for step in range(max_steps):
        reply = model(messages)
        messages.append(reply)
        calls = reply.get("tool_calls")
        if not calls:
            return reply["content"]
        last = step == max_steps - 1
        for call in calls:
            content = "error: not run, step limit reached" if last else _run(tools, call)
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": content})
    raise StepLimitError(f"no answer after {max_steps} model calls")


def _run(tools: dict, call: dict) -> str:
    name = call["function"]["name"]
    if name not in tools:
        return f"error: unknown tool {name}"
    try:
        arguments = json.loads(call["function"].get("arguments"))
    except (TypeError, json.JSONDecodeError) as e:
        return f"error: arguments are not valid JSON: {e}"
    if not isinstance(arguments, dict):
        return "error: arguments must be a JSON object"
    try:
        result = tools[name](**arguments)
        return result if isinstance(result, str) else json.dumps(result)
    except Exception as e:
        return f"error: {type(e).__name__}: {e}"
