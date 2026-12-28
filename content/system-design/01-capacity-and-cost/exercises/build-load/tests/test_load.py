import pytest
from load import Team, concurrency, peak_request_rate

SPOKE = Team(
    users=200, questions_per_user_per_day=30, calls_per_question=2, active_hours=10, peak_factor=3
)


def test_one_quiet_shop():
    team = Team(10, 36, 1, active_hours=1, peak_factor=1)
    assert peak_request_rate(team) == pytest.approx(0.1), "10 x 36 x 1 calls over 3600 seconds."


def test_spoke_peak():
    assert peak_request_rate(SPOKE) == pytest.approx(1.0), (
        "12,000 calls in 10 hours is 0.33 a second on average, and the peak is 3 times that. "
        "Did you count calls per question and the peak factor?"
    )


def test_in_flight():
    assert concurrency(2.0, 8.0) == pytest.approx(16.0), (
        "2 calls arrive every second and each stays 8 seconds. How many are inside at once?"
    )
