# The breaker that stays open

The model was down for a minute. An hour later, Spoke's assistant still says "unavailable". The fault is in `breaker.py`, a small class with three methods:

| Method | Called when |
|---|---|
| `allow()` | before a request: may it be sent? |
| `record_success()` | after a request that worked |
| `record_failure()` | after a request that failed |

[[scene: breaker-states]]

It should work like this. `threshold` failures in a row open it. While open, `allow()` says no. After `cooldown_s` seconds it says yes exactly once, for a trial. A good trial closes it; a bad one opens it for another full cooldown.

The tests use a pretend clock, so nothing really waits. There is one bug.

**You are done when** the check says all tests passed: after a good trial, requests flow again.
