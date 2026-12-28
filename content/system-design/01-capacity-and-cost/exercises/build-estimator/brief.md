# Build the estimator

Spoke wants to know, before Monday, whether the assistant will hold in 40 shops and what it will cost. Implement the five functions in `estimator.py`. The data classes are given.

[[scene: estimator]]

| Function | Returns |
|---|---|
| `peak_request_rate(team)` | model calls per **second** in the busiest period: the average over the active hours, times `peak_factor` |
| `concurrency(rate, latency_s)` | average calls in flight |
| `tokens_per_minute(rate, call)` | `{"input": ..., "output": ...}` tokens per minute that count against the limits |
| `monthly_cost(calls, call, prices)` | dollars for that many calls |
| `first_limit(call, limits)` | `(name, rate)`: the limit reached first as traffic grows, and the calls per second at which it is full. `name` is `"rpm"`, `"itpm"` or `"otpm"` |

Rules:

- `call.input_tokens` is **all** input sent. `call.cached_input_tokens` is the part of it read from the cache.
- This provider does not count cached input against the input limit (ITPM). It still bills it, at the cached price.
- Prices are dollars per **million** tokens.
- A limit that a call uses none of is never full, so `first_limit` skips it. A fully cached call uses none of the input limit. Every call uses one request, so there is always an answer: a call with no tokens returns `("rpm", limits.rpm / 60)`.
- If two limits are full at the same rate, `first_limit` returns the first of them in this order: `rpm`, `itpm`, `otpm`.
- Return exact numbers. Do not round.

## Try it on a real model

`main.py` sends one question to your configured model, reads the real token counts and latency, then runs your estimator for 40 shops. Run it with `lab run build-estimator` once your functions work. The prices and limits in it are placeholders: put your provider's in.
