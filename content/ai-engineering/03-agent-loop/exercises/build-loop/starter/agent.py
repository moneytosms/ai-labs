"""Spoke's tool-calling loop."""

from calls import run_call  # noqa: F401  runs one call for you


class StepLimitError(Exception):
    """The model was still asking for tools after max_steps calls."""


def run_agent(model, tools: dict, messages: list, max_steps: int = 8) -> str:
    """Run the model until it answers in text. Appends to messages. See the brief."""
    raise NotImplementedError("write the loop")
