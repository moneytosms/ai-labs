from breaker import Breaker


class FakeClock:
    t = 0.0

    def now(self):
        return self.t


def opened():
    clock = FakeClock()
    breaker = Breaker(clock, threshold=3, cooldown_s=30)
    for _ in range(3):
        breaker.record_failure()
    return breaker, clock


def test_opens_after_three_failures():
    breaker, _ = opened()
    assert breaker.allow() is False, "Three failures in a row: nothing should be sent."


def test_one_trial_after_the_cooldown():
    breaker, clock = opened()
    clock.t = 30
    assert breaker.allow() is True, "The cooldown is over, so one trial may go."
    assert breaker.allow() is False, "Only one, until it reports back."


def test_a_good_trial_closes_it():
    breaker, clock = opened()
    clock.t = 30
    breaker.allow()
    breaker.record_success()
    assert breaker.allow() is True and breaker.allow() is True, (
        "The trial worked, so requests should flow again. What is `state` now?"
    )


def test_a_bad_trial_opens_it_again():
    breaker, clock = opened()
    clock.t = 30
    breaker.allow()
    breaker.record_failure()
    clock.t = 59
    assert breaker.allow() is False, "A failed trial starts a full new cooldown."
    clock.t = 60
    assert breaker.allow() is True
