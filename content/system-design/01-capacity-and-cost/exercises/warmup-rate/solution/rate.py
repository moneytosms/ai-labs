def calls_per_second(calls_per_day: float, active_hours: float) -> float:
    """Average model calls per second while the shops are open."""
    return calls_per_day / (active_hours * 3600)
