"""Stops calls to a service that keeps failing."""


class Unavailable(Exception):
    """Gave up. The caller should use its degraded mode."""


class CircuitOpen(Unavailable):
    """Not even tried, because recent calls kept failing."""


class Breaker:
    def __init__(self, clock, threshold: int = 3, cooldown_s: float = 30):
        self.clock = clock
        self.threshold = threshold
        self.cooldown_s = cooldown_s
        self.state = "closed"  # "closed", "open" or "half-open"
        self.failures = 0
        self.opened_at = 0.0

    def allow(self) -> bool:
        """May a request be sent now?"""
        if self.state == "open" and self.clock.now() - self.opened_at >= self.cooldown_s:
            self.state = "half-open"
            return True
        return self.state == "closed"

    def record_success(self) -> None:
        self.state = "closed"
        self.failures = 0

    def record_failure(self) -> None:
        self.failures += 1
        if self.state == "half-open" or self.failures >= self.threshold:
            self.state = "open"
            self.opened_at = self.clock.now()
