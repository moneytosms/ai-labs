"""Capacity and cost estimates for a model-backed assistant. See the brief."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Team:
    users: int
    questions_per_user_per_day: float
    calls_per_question: float
    active_hours: float  # hours a day in which the questions arrive
    peak_factor: float  # busiest period divided by the average


@dataclass(frozen=True)
class Call:
    input_tokens: int  # all input, including the cached part
    cached_input_tokens: int
    output_tokens: int


@dataclass(frozen=True)
class Prices:  # dollars per million tokens
    input: float
    cached_input: float
    output: float


@dataclass(frozen=True)
class Limits:  # per minute
    rpm: int  # requests
    itpm: int  # uncached input tokens
    otpm: int  # output tokens


def peak_request_rate(team: Team) -> float:
    """Model calls per second in the busiest stretch. You wrote this in the last step."""
    calls = team.users * team.questions_per_user_per_day * team.calls_per_question
    return calls / (team.active_hours * 3600) * team.peak_factor


def concurrency(rate: float, latency_s: float) -> float:
    """Average calls in flight. You wrote this in the last step."""
    return rate * latency_s


def tokens_per_minute(rate: float, call: Call) -> dict[str, float]:
    """{"input": ..., "output": ...} counted against the limits at `rate` calls per second."""
    uncached = call.input_tokens - call.cached_input_tokens
    return {"input": rate * 60 * uncached, "output": rate * 60 * call.output_tokens}


def monthly_cost(calls: float, call: Call, prices: Prices) -> float:
    """Dollars for `calls` calls of this shape."""
    uncached = call.input_tokens - call.cached_input_tokens
    per_million = (
        uncached * prices.input
        + call.cached_input_tokens * prices.cached_input
        + call.output_tokens * prices.output
    )
    return calls * per_million / 1_000_000


def first_limit(call: Call, limits: Limits) -> tuple[str, float]:
    """(limit name, calls per second at which it is full) for the limit reached first."""
    one = tokens_per_minute(1 / 60, call)  # tokens used by a single call
    used = {"rpm": 1, "itpm": one["input"], "otpm": one["output"]}
    full = {k: getattr(limits, k) / v / 60 for k, v in used.items() if v}
    name = min(full, key=full.get)
    return name, full[name]
