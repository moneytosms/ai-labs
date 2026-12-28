"""Spoke's tool-calling loop."""


class StepLimitError(Exception):
    """The model was still asking for tools after max_steps calls."""


def run_agent(model, tools: dict, messages: list, max_steps: int = 8) -> str:
    """Run the model until it answers in text. Appends to messages. See the brief."""
    raise NotImplementedError("write the loop")
