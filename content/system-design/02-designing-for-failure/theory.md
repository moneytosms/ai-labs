# Designing for failure

One afternoon Spoke's model provider slows from 2 seconds a reply to 40. Customers cannot book a repair. The booking form does not use the model at all, yet the whole site is down.

The site has 20 workers. The assistant gets 1 question a second. At 2 seconds each, 2 workers are busy with it. At 40 seconds, the assistant wants 40. It gets all 20, and booking requests wait behind them. A slow dependency is worse than a dead one: a dead one fails fast and frees the worker.

## Timeouts and deadlines

A **timeout** limits one wait. A **deadline** limits the whole operation: every attempt, every pause between them. The user cares about the deadline.

Set it once, at the start, and give each attempt the smaller of its own timeout and the time left. When nothing is left, stop. Library timeouts are often narrower than they sound. In HTTPX the read timeout is the longest gap between chunks of data, so a reply that trickles in can outlast it.

A timeout also tells you nothing about what happened on the other side. The work may be done.

## Retries multiply load

Retries fix brief faults. During overload they feed it.

<details class="predict"><summary>Predict: the browser, your API and your model client each make up to 3 attempts. The provider is failing. How many calls does one click cause?</summary>

Up to **27**. Attempts multiply through layers: 3 x 3 x 3. Five layers would make 243. The service that most needs fewer requests gets many times more.

</details>

So:

- **Retry at one layer.** The others pass the error up.
- **Retry only what can succeed.** Connection errors, timeouts, 429 and most 5xx can. A 400 or 401 fails the same way forever.
- **Back off, with jitter.** Wait longer each time, and a random amount. Without randomness, clients that failed together return together. If the server sends `retry-after`, wait at least that long.
- **Keep a budget.** Limit attempts per request, and also retries as a share of all requests, for example 10%. When everything is failing, the second limit is what holds.

## Idempotency keys

The model decides to book a slot. Your client calls the booking API. The booking is saved, the reply is lost, the client retries. Two bookings.

An **idempotent** operation has the same effect however many times it runs. Creating a booking does not, so make it: the caller generates a key, sends it with the request, and the server stores it with the result. A repeat with the same key gets the stored result and does nothing.

The key belongs to the **intent**, not the attempt. Create it once, before the first attempt. A fresh key per attempt protects nothing. The server has to honour it: a key that nobody checks is decoration.

## Circuit breakers

If the last many calls failed, the next one probably will too. A **circuit breaker** stops trying for a while.

![Circuit breaker states: closed opens after repeated failures, open becomes half-open after a cooldown, a successful trial closes it and a failed one reopens it](assets/breaker.svg)

- **Closed:** calls pass. Count failures.
- **Open:** calls fail at once, without touching the provider.
- **Half-open:** after a cooldown, let a trial through. Success closes it. Failure opens it again.

Failing at once is the point. It frees workers, spares the provider and lets you switch to something else immediately.

[[exercise: debug-resilience]]

## Degraded modes

Decide in advance what the product does without the model. An error page is one choice, rarely the best.

| Feature | When the model is unavailable |
|---|---|
| Booking | A plain form. It should never have needed the model |
| Manual questions | Show the search results without a written answer |
| Booking summaries | Do them later from a queue |

Keep the model out of the critical path where you can. Where you cannot, cap how many workers may wait on it (a **bulkhead**), so the rest of the site keeps running.

Test the degraded path. Code that runs only during an outage is code that has never run.

## One design

The pieces depend on each other. A timeout without a retry policy gives up too early. A retry without a key books twice. Retries without a budget or breaker turn a slow provider into a dead one. A breaker without a fallback just fails faster.

[[exercise: design-degraded]]

## Where it breaks

- **Slow but under the timeout.** Nothing fails, the breaker stays closed, and workers still run out. Limit concurrency too.
- **Wrong, not down.** A confident bad answer is a 200. No timeout or breaker sees it. Validate tool arguments, and have a person confirm actions that matter.
- **Abandoned work.** You gave up at 10 seconds but the server keeps generating, and you may still pay. Pass deadlines down where the other side accepts them.
- **A breaker per process.** Fifty processes each learn about the outage separately and each send their own trials.
- **A 429 that will not pass.** A spend limit can answer 429 for weeks. Retrying cannot help; someone has to be told.
