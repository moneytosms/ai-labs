# Warm-up: calls per second

One day of Spoke's questions adds up to a number of model calls. Limits and servers care about how many arrive **each second**.

In `rate.py`, finish `calls_per_second(calls_per_day, active_hours)`. The calls are spread over the hours the shops are open, not over 24.

Worked example: 7,200 calls in 2 hours. 2 hours is 2 x 3600 = 7,200 seconds, so that is 1 call a second.

**You are done when** the check says both tests passed.
