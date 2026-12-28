# Designing for failure

One afternoon the company that runs Spoke's model has a bad day. Replies that took 2 seconds now take 40. Soon customers cannot book a repair, although the booking form never uses the model.

A web server handles visitors with a fixed number of **workers**, here 20. A worker does one thing at a time, including waiting.

[[scene: stuck-workers]]

A very slow service is worse than a dead one. A dead one fails at once and frees the worker.

This lesson is a handful of small rules that stop this.

## Try again, sometimes

A request can fail for a passing reason: the network hiccups, or the service is busy. Sending it again is a **retry**, and it often works.

Some failures never pass. A wrong API key stays wrong.

[[scene: what-to-retry]]

[[exercise: warmup-retry]]

## Know when to stop

A **timeout** is how long one attempt waits. Retries create a new problem: three attempts of 4 seconds are 12 seconds, or more with pauses.

A **deadline** is one limit for the whole job. You set it once. Each attempt gets its usual timeout or the time left, whichever is smaller:

```python
deadline = now + 10
timeout = min(4, deadline - now)
```

[[scene: deadline]]

(The timeout in `httpx`, a Python library for HTTP, limits each silent gap, not the whole reply. A reply that trickles in can run longer.)

## Do not pile on

When a service is struggling, every retry is extra work for it. Often several programs in a chain each retry.

<details class="predict"><summary>Predict: the browser, your server and the code that calls the model each try up to 3 times. The model is failing. How many calls can one click cause?</summary>

Up to **27**. Each layer repeats everything below it: 3 x 3 x 3.

</details>

[[scene: multiply]]

So retry in **one** place. Then:

- **Wait longer each time**, which is called backing off.
- **Add some randomness**, called jitter, so that thousands of users who failed together do not all return together.
- **Cap the total.** For example, allow retries to be at most 10% of all requests.

## Do not do it twice

A timeout means you stopped waiting. It does not say whether the work was done.

[[scene: double-booking]]

The fix is an **idempotency key**: a ticket number sent with the request. The server remembers it, and a repeat gets the first answer back instead of a second booking.

[[scene: with-key]]

Make the key once for the booking, before the first attempt. A new key on each attempt protects nothing.

## Stop asking

If the last several calls failed, the next one probably will too. A **circuit breaker** is a small piece of code that remembers this and stops calling for a while. Like the fuse in a house, "open" means cut off.

[[scene: breaker]]

Refusing at once frees your workers and gives the service room to recover. The single test call after the wait is the **trial**.

[[exercise: debug-breaker]]

## All together

Now combine them: a deadline, one key, the right errors and the breaker.

[[exercise: debug-resilience]]

## When the model is gone

Decide before the outage what your product still does. That is its **degraded mode**.

| Feature | With the model gone |
|---|---|
| Booking | A plain form. It never needed the model |
| Manual questions | Search results, with no written answer |
| Booking summaries | Written later, from a queue |

Where a page must use the model, let only some workers wait on it, so the rest stay free. And try the degraded mode on purpose now and then. Code that only runs during an outage has never run.

[[exercise: design-degraded]]

## Where it breaks

- **Slow, but inside the timeout.** Nothing counts as failed, the breaker stays closed, and workers still run out. Limit how many may wait at once.
- **Wrong, not down.** A confident bad answer arrives with status 200, which means success. Check what the model asks your code to do, and have a person confirm a booking.
- **Work nobody wants.** You gave up, but the service keeps writing its answer and you may still pay for it.
- **Many copies of your server.** Each has its own breaker and learns about the outage on its own.
- **A spending cap.** A monthly cap can refuse requests until it resets or is raised. Depending on the provider it arrives as a 429 or a 400. Read the error code and tell someone.
