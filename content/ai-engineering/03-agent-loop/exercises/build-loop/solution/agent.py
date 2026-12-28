"""Spoke's tool-calling loop."""

from calls import run_call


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
            content = "error: not run, step limit reached" if last else run_call(tools, call)
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": content})
    raise StepLimitError(f"no answer after {max_steps} model calls")

