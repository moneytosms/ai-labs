import pytest
from rate import calls_per_second


def test_one_shop_hour():
    assert calls_per_second(3600, 1) == pytest.approx(1.0), (
        "3,600 calls in one hour is one every second. An hour has 3600 seconds."
    )


def test_spoke_day():
    assert calls_per_second(12_000, 10) == pytest.approx(1 / 3), (
        "12,000 calls over a 10 hour day. Divide by the seconds the shops are open, not by 24 hours."
    )
