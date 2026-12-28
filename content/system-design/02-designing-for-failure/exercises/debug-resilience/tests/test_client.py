import httpx
import pytest
from client import Breaker, CircuitOpen, Client, Unavailable

URL = "https://spoke.test/bookings"


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def now(self):
        return self.t

    def sleep(self, seconds):
        assert seconds >= 0, "Never sleep a negative time."
        self.t += seconds


class Server:
    """Plays a script of outcomes, then repeats the last one.

    An outcome is a status code, or "timeout": the request is processed but the reply never
    arrives. Bookings are deduplicated by Idempotency-Key, as a real booking API would.
    """

    def __init__(self, clock, *script):
        self.clock = clock
        self.script = list(script)
        self.keys = []
        self.timeouts = []
        self.bookings = set()

    def __call__(self, request):
        outcome = self.script.pop(0) if len(self.script) > 1 else self.script[0]
        self.keys.append(request.headers.get("Idempotency-Key"))
        wait = request.extensions["timeout"]["read"]
        self.timeouts.append(wait)
        if outcome in (200, "timeout"):
            self.bookings.add(self.keys[-1])
        if outcome == "timeout":
            self.clock.t += wait
            raise httpx.ReadTimeout("no reply", request=request)
        return httpx.Response(outcome, json={"ok": outcome == 200})

    @property
    def calls(self):
        return len(self.keys)


def make(*script, threshold=100, **options):
    clock = FakeClock()
    server = Server(clock, *script)
    breaker = Breaker(clock, threshold=threshold, cooldown_s=30)
    http = httpx.Client(transport=httpx.MockTransport(server))
    options.setdefault("rand", lambda: 1.0)
    return Client(http, breaker, clock, **options), server, clock


def test_success_needs_one_attempt():
    client, server, _ = make(200)
    assert client.post(URL, {}) == {"ok": True}, "A 200 returns its reply at once."
    assert server.calls == 1, "Retry only what can pass: a 200 is sent once, never retried."


def test_total_time_stays_within_the_budget():
    client, server, clock = make("timeout", budget_s=10, attempt_timeout_s=4, max_attempts=5)
    with pytest.raises(Unavailable):
        client.post(URL, {})
    assert clock.t <= 10, (
        f"The caller was promised 10s and waited {clock.t}s. The deadline belongs to the whole "
        "call, and each attempt may only use what is left of it."
    )
    assert all(0 < t <= 4 for t in server.timeouts), f"Attempt timeouts were {server.timeouts}."
    assert server.calls >= 2, "There is time for a retry."


def test_backoff_does_not_sleep_past_the_deadline():
    client, _, clock = make(503, budget_s=1, max_attempts=5)
    with pytest.raises(Unavailable):
        client.post(URL, {})
    assert clock.t <= 1, f"Slept until {clock.t}s on a 1s budget. Pauses count too."


def test_a_lost_reply_does_not_book_twice():
    client, server, _ = make("timeout", 200)
    client.post(URL, {"slot": "mon-9"})
    assert len(server.bookings) == 1, (
        "The first attempt booked the slot and the reply was lost. The retry must be "
        "recognisable as the same booking."
    )


def test_separate_bookings_get_separate_keys():
    client, server, _ = make(200)
    client.post(URL, {"slot": "mon-9"})
    client.post(URL, {"slot": "mon-9"})
    assert None not in server.keys and len(server.bookings) == 2, (
        "Two calls are two intents, even with the same body."
    )


@pytest.mark.parametrize("status", [429, 500, 503, 529])
def test_retries_errors_that_can_pass(status):
    client, server, _ = make(status, 200)
    assert client.post(URL, {}) == {"ok": True}, (
        f"Retry only what can pass: a {status} is retried, and the 200 that follows is returned."
    )
    assert server.calls == 2, f"Retry only what can pass: a {status} gets exactly one retry."


@pytest.mark.parametrize("status", [400, 401, 404, 422])
def test_does_not_retry_errors_that_cannot_pass(status):
    client, server, clock = make(status)
    with pytest.raises(httpx.HTTPStatusError):
        client.post(URL, {})
    assert (server.calls, clock.t) == (1, 0), (
        f"A {status} fails the same way every time. Raise it at once."
    )


def test_bad_requests_do_not_open_the_breaker():
    client, server, _ = make(400, 400, 400, 400, 200, threshold=3)
    for _ in range(4):
        with pytest.raises(httpx.HTTPStatusError):
            client.post(URL, {})
    assert client.post(URL, {}) == {"ok": True}, "A 400 means the service is up."


def open_breaker(*then):
    client, server, clock = make(503, 503, 503, *then, threshold=3)
    with pytest.raises(Unavailable):
        client.post(URL, {})
    assert server.calls == 3, (
        "Breaker: each failed attempt is reported, and three in a row open it. "
        "Retry only what can pass: 503 is tried up to 3 times, then Unavailable."
    )
    return client, server, clock


def test_open_breaker_sends_nothing():
    client, server, clock = open_breaker(200)
    clock.t += 29
    with pytest.raises(CircuitOpen):
        client.post(URL, {})
    assert server.calls == 3, "While open, fail at once without calling the service."


def test_breaker_closes_after_a_successful_trial():
    client, server, clock = open_breaker(200)
    clock.t += 30
    client.post(URL, {})
    for _ in range(3):
        assert client.post(URL, {}) == {"ok": True}, (
            "The trial succeeded, so the service is back. What state is the breaker in now?"
        )
    server.script = [503, 200]
    assert client.post(URL, {}) == {"ok": True}, "After recovery, one blip must not reopen it."


def test_failed_trial_reopens_for_a_full_cooldown():
    client, server, clock = open_breaker(503, 200)
    clock.t += 30
    with pytest.raises(Unavailable):
        client.post(URL, {})
    assert server.calls == 4, "Exactly one trial, and no retry once it fails."
    clock.t += 29
    with pytest.raises(CircuitOpen):
        client.post(URL, {})
    clock.t += 1
    assert client.post(URL, {}) == {"ok": True}, (
        "Breaker: once the full cooldown has passed, one trial is allowed and a good trial closes it."
    )


def test_a_trial_answered_with_a_4xx_closes_the_breaker():
    client, server, clock = open_breaker(400, 200)
    clock.t += 30
    with pytest.raises(httpx.HTTPStatusError):
        client.post(URL, {})
    assert client.post(URL, {}) == {"ok": True}, (
        "A 400 on the trial proves the service is answering. If the breaker is still waiting "
        "for a result, it waits forever."
    )


def test_only_one_trial_at_a_time():
    clock = FakeClock()
    breaker = Breaker(clock, threshold=1, cooldown_s=30)
    breaker.record_failure()
    clock.t += 30
    assert breaker.allow() is True
    assert breaker.allow() is False, "Until the trial reports back, nobody else gets through."
