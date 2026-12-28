import pytest
from estimator import (
    Call,
    Limits,
    Prices,
    Team,
    concurrency,
    first_limit,
    monthly_cost,
    peak_request_rate,
    tokens_per_minute,
)

SPOKE = Team(
    users=200, questions_per_user_per_day=30, calls_per_question=2, active_hours=10, peak_factor=3
)
CALL = Call(input_tokens=5000, cached_input_tokens=4000, output_tokens=500)
PRICES = Prices(input=3.0, cached_input=0.3, output=15.0)
LIMITS = Limits(rpm=80, itpm=100_000, otpm=20_000)


def test_peak_rate_counts_every_call_in_active_hours():
    assert peak_request_rate(SPOKE) == pytest.approx(1.0), (
        "12,000 calls in 10 active hours is 0.33 a second on average, and the peak is 3x that. "
        "Check calls per question, hours (not 24) and the peak factor, and return per second."
    )


def test_concurrency_is_littles_law():
    assert concurrency(2.0, 8.0) == pytest.approx(16.0), (
        "2 arrivals a second, each staying 8 seconds: how many are inside at once?"
    )


def test_cached_input_does_not_count_against_the_input_limit():
    assert tokens_per_minute(1.0, CALL) == pytest.approx({"input": 60_000, "output": 30_000}), (
        "Per minute, and only the 1,000 uncached input tokens of each call count. "
        "cached_input_tokens is part of input_tokens, not on top of it."
    )


def test_monthly_cost_prices_cached_input_separately():
    assert monthly_cost(312_000, CALL, PRICES) == pytest.approx(3650.4), (
        "Per call: 1,000 tokens at $3, 4,000 at $0.30 and 500 at $15, all per million. "
        "Each input token is billed once, and cached ones are not free."
    )


def test_output_limit_is_reached_first_although_output_is_smallest():
    name, rate = first_limit(CALL, LIMITS)
    assert name == "otpm", (
        "Compare each limit with what one call uses of it. 20,000 / 500 = 40 calls a minute, "
        "fewer than the 80 requests or 100 calls of input."
    )
    assert rate == pytest.approx(40 / 60), "The rate is in calls per second, not per minute."


def test_small_calls_hit_the_request_limit():
    name, rate = first_limit(Call(300, 0, 50), LIMITS)
    assert (name, rate) == ("rpm", pytest.approx(80 / 60)), (
        "Short calls run out of requests per minute long before tokens."
    )


def test_losing_the_cache_moves_the_limit_to_input():
    name, rate = first_limit(Call(20_000, 0, 500), LIMITS)
    assert (name, rate) == ("itpm", pytest.approx(5 / 60))
    name, _ = first_limit(Call(20_000, 19_000, 500), LIMITS)
    assert name == "otpm", "With a warm cache only 1,000 input tokens count."


def test_fully_cached_call_never_reaches_the_input_limit():
    name, _ = first_limit(Call(5000, 5000, 500), LIMITS)
    assert name == "otpm", "A limit that a call uses none of is never full. Don't divide by zero."


def test_ties_go_to_the_first_limit_in_order():
    name, _ = first_limit(Call(1000, 0, 200), Limits(rpm=50, itpm=50_000, otpm=10_000))
    assert name == "rpm", "All three are full at 50 calls a minute. Order: rpm, itpm, otpm."
    name, _ = first_limit(Call(1000, 0, 1000), Limits(rpm=100, itpm=50_000, otpm=50_000))
    assert name == "itpm", "Input and output tie, and input comes first in the order."


def test_a_call_with_no_tokens_is_limited_by_requests():
    assert first_limit(Call(0, 0, 0), LIMITS) == ("rpm", pytest.approx(80 / 60))
