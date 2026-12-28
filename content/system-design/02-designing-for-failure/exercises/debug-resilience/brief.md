# Fix the client that made it worse

`client.py` sends Spoke's booking and model requests. It was added after an outage. During the next one, users waited far longer than promised, bikes were booked twice, and the assistant stayed "unavailable" long after the provider recovered. Fix it. The tests use a fake clock and a fake server, so nothing really sleeps.

[[scene: client-parts]]

What it must do:

1. **One deadline.** A call to `post` takes at most `budget_s` seconds in total, attempts and pauses included. No attempt waits longer than `attempt_timeout_s` or than the time left.
2. **One intent, one key.** Every attempt of one `post` call sends the same `Idempotency-Key`. Another call to `post` sends a different one.
3. **Retry only what can succeed:** transport errors (including timeouts), 429 and 5xx. Any other 4xx raises `httpx.HTTPStatusError` at once. It means the service is working and the request is wrong, so it does not count against the breaker.
4. **Breaker.** `threshold` failed attempts in a row open it. While open, nothing is sent and `post` raises `CircuitOpen`. After `cooldown_s`, exactly one trial is allowed. Success closes the breaker; failure opens it for another full cooldown. A trial answered with a 4xx other than 429 is a success for the breaker (the service answered), so it closes, and `post` still raises `httpx.HTTPStatusError`.
5. When it gives up after retrying, `post` raises `Unavailable`.
