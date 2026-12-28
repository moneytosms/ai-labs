# How busy does it get?

You can turn a day's calls into calls per second. Now find the two numbers that decide how big your system must be. In `load.py`, write:

1. `peak_request_rate(team)`, model calls per second in the busiest stretch:
   - calls in a day = users x questions each x calls per question
   - spread them over the active hours (`calls_per_second`, already written in `load.py`, does this for you)
   - multiply by `peak_factor`, how much busier the peak is than the average
2. `concurrency(rate, latency_s)`, how many calls are in flight. `latency_s` is how long one call takes.

Worked example: 10 users ask 36 questions each, 1 call per question, over 1 hour. That is 360 calls, 0.1 a second. With a peak factor of 2, the peak is 0.2 a second. If each call takes 5 seconds, 0.2 x 5 = 1 is in flight.

**You are done when** the check says all tests passed. You will then know Spoke's peak: about one call a second.
