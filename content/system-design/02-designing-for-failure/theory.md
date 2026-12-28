# Designing for failure

One afternoon Spoke's model provider slows from 2 seconds a reply to 40. Customers cannot book a repair, although the booking form never calls the model.

[[scene: stuck-workers]]

The fix is not one setting. It is a few small rules that work together.

A slow dependency is worse than a dead one. A dead one fails fast and frees the worker.

## Timeouts and deadlines

A **timeout** limits one wait. A **deadline** limits the whole operation: every attempt and every pause. The user cares about the deadline.

[[scene: deadline]]

Library timeouts are often narrower than they sound. In HTTPX the read timeout is the longest gap between chunks, so a trickling reply can outlast it.

## Retries multiply load

Retries fix brief faults. During overload they feed it.

<details class="predict"><summary>Predict: the browser, your API and your model client each make up to 3 attempts. The provider is failing. How many calls does one click cause?</summary>

Up to **27**: 3 x 3 x 3. Attempts multiply through layers. Five layers would make 243.

</details>

[[scene: multiply]]

So retry at **one** layer, and only what can succeed.

[[scene: what-to-retry]]

- **Back off, with jitter.** Wait longer each time, and a random amount, so clients that failed together do not return together. Obey `retry-after`.
- **Keep a budget.** Cap attempts per request, and retries as a share of all requests, say 10%.

## Idempotency keys

Creating a booking twice makes two bookings. An **idempotency key** makes a repeat harmless.

A timeout says nothing about what happened on the other side. The work may be done.

[[scene: double-booking]]

The key belongs to the **intent**, not the attempt: a fresh key per attempt protects nothing. The server has to store and check it.

## Circuit breakers

If the last many calls failed, the next one probably will too. A **circuit breaker** stops trying for a while.

[[scene: breaker]]

Failing at once frees workers, spares the provider and lets you switch to something else immediately.

[[exercise: debug-resilience]]

## Degraded modes

Decide in advance what the product does without the model.

[[scene: degraded]]

Where the model must stay in the path, cap how many workers may wait on it (a **bulkhead**). And test the degraded path: code that runs only in an outage has never run.

## One design

A timeout without a retry gives up early. A retry without a key books twice. Retries without a budget turn a slow provider into a dead one. A breaker without a fallback only fails faster.

[[exercise: design-degraded]]

## Where it breaks

- **Slow but under the timeout.** Nothing fails, the breaker stays closed, and workers still run out. Limit concurrency too.
- **Wrong, not down.** A confident bad answer is a 200. Validate tool arguments, and have a person confirm actions that matter.
- **Abandoned work.** You gave up, but the server keeps generating and you may still pay.
- **A breaker per process.** Fifty processes each learn about the outage separately and send their own trials.
- **A refusal that will not pass.** A monthly spending cap blocks requests until it resets or is raised. It may arrive as a 429 or a 400, depending on the provider and who set it. Read the error code and tell someone.
