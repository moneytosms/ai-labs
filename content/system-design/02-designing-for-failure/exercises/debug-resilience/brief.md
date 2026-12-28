# Fix the client that made it worse

You have the pieces: which errors to retry, and a working breaker. `client.py` puts them together to send Spoke's booking requests, and it gets them wrong. In the last outage users waited far longer than promised and bikes were booked twice.

[[scene: client-parts]]

`client.py` uses `httpx`, a Python library for sending HTTP requests. In the tests a pretend server and a pretend clock stand in, so nothing really waits. `breaker.py` is correct; you only change `client.py`.

What `post` must do:

1. **One deadline.** It takes at most `budget_s` seconds in total, attempts and pauses included. No attempt waits longer than `attempt_timeout_s`, or than the time left.
2. **One booking, one key.** Every attempt of one `post` call sends the same `Idempotency-Key` header. The next call to `post` sends a different one.
3. **Retry only what can pass:** timeouts and other network errors, 429 and 5xx. Any other 4xx raises `httpx.HTTPStatusError` at once. It shows the service is working, so tell the breaker it was a success, including when it was the trial.
4. **Breaker.** Ask `allow()` before each attempt. If it says no, raise `CircuitOpen`. Report each attempt's result.
5. When it gives up after retrying, raise `Unavailable`.

The pattern for a deadline, on a different job:

```python
deadline = clock.now() + 60          # once, before any trying
left = deadline - clock.now()        # later, as often as you need
wait = min(5, left)                  # never longer than what is left
```

**You are done when** the check says all tests passed. Fix one thing, run the check, and watch the failures drop.
