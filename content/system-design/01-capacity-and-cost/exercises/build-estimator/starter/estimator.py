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
    raise NotImplementedError


def monthly_cost(calls: float, call: Call, prices: Prices) -> float:
    """Dollars for `calls` calls of this shape."""
    raise NotImplementedError


def first_limit(call: Call, limits: Limits) -> tuple[str, float]:
    """(limit name, calls per second at which it is full) for the limit reached first."""
    raise NotImplementedError
