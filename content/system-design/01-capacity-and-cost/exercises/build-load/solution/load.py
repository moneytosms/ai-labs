"""How many model calls arrive, and how many are open at once."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Team:
    users: int
    questions_per_user_per_day: float
    calls_per_question: float
    active_hours: float  # hours a day in which the questions arrive
    peak_factor: float  # busiest stretch divided by the average


def calls_per_second(calls_per_day: float, active_hours: float) -> float:
    return calls_per_day / (active_hours * 3600)


def peak_request_rate(team: Team) -> float:
    """Model calls per second in the busiest stretch."""
    calls = team.users * team.questions_per_user_per_day * team.calls_per_question
    return calls_per_second(calls, team.active_hours) * team.peak_factor



def concurrency(rate: float, latency_s: float) -> float:
    """Average calls in flight at `rate` calls per second."""
    return rate * latency_s
