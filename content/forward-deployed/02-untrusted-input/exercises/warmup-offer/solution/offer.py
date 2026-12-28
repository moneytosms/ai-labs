def offered(tools: list[str], outbound: set[str], tainted: bool) -> list[str]:
    """Which tools may the model be offered right now? Sorted by name."""
    return sorted(t for t in tools if not (tainted and t in outbound))
