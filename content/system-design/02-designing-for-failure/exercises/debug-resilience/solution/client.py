"""HTTP client for Spoke's booking and model calls."""

import random
import time
import uuid

import httpx
from breaker import Breaker, CircuitOpen, Unavailable


class Clock:
    now = staticmethod(time.monotonic)
    sleep = staticmethod(time.sleep)


class Client:
    def __init__(
        self,
        http: httpx.Client,
        breaker: Breaker,
        clock=Clock,
        budget_s: float = 10,
        attempt_timeout_s: float = 4,
        max_attempts: int = 3,
        rand=random.random,
    ):
        self.http = http
        self.breaker = breaker
        self.clock = clock
        self.budget_s = budget_s
        self.attempt_timeout_s = attempt_timeout_s
        self.max_attempts = max_attempts
        self.rand = rand

    def post(self, url: str, body: dict) -> dict:
        key = str(uuid.uuid4())
        deadline = self.clock.now() + self.budget_s
        last_error = None
        for attempt in range(self.max_attempts):
            if not self.breaker.allow():
                raise CircuitOpen("too many recent failures")
            try:
                response = self.http.post(
                    url,
                    json=body,
                    headers={"Idempotency-Key": key},
                    timeout=min(self.attempt_timeout_s, deadline - self.clock.now()),
                )
            except httpx.TransportError as error:
                self.breaker.record_failure()
                last_error = error
            else:
                if response.status_code == 429 or response.status_code >= 500:
                    self.breaker.record_failure()
                    last_error = httpx.HTTPStatusError(
                        "retryable", request=response.request, response=response
                    )
                else:
                    self.breaker.record_success()
                    response.raise_for_status()
                    return response.json()

            # Exponential backoff with full jitter.
            delay = self.rand() * 0.5 * 2**attempt
            if delay >= deadline - self.clock.now():
                break
            if attempt + 1 < self.max_attempts:
                self.clock.sleep(delay)
        raise Unavailable("gave up") from last_error
