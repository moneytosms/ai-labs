# Tokens, money and the first limit

Calls are not all the same size. This step asks what each call **uses**: room under your limits, and money.

[[scene: estimator]]

Write three functions in `estimator.py`. The data classes are given, and so are the two functions from the last step.

| Function | Returns |
|---|---|
| `tokens_per_minute(rate, call)` | `{"input": ..., "output": ...}` tokens per minute that count against your limits, at `rate` calls per **second** |
| `monthly_cost(calls, call, prices)` | dollars for that many calls |
| `first_limit(call, limits)` | `(name, rate)`: the limit you reach first as traffic grows, and the calls per second that fill it |

## Worked example

A small call: 300 input tokens, 100 of them cached, 200 output tokens. Traffic is 0.5 calls a second, which is 30 a minute.

- **Tokens a minute.** Fresh input is 300 - 100 = 200, so input is 30 x 200 = 6,000. Output is 30 x 200 = 6,000.
- **Cost of 1,000 calls** at $2 input, $1 cached, $4 output per million tokens: one call is (200 x 2 + 100 x 1 + 200 x 4) / 1,000,000 = $0.0013, so $1.30.
- **First limit** with 60 requests, 30,000 input and 4,000 output tokens a minute: requests fill at 60 calls a minute, input at 30,000 / 200 = 150, output at 4,000 / 200 = 20. Output is first, at 20 a minute: `("otpm", 20 / 60)`.

`rpm` means requests per minute, `itpm` input tokens per minute, `otpm` output tokens per minute.

## Rules

- `call.input_tokens` is **all** input sent. `call.cached_input_tokens` is the part of it read from the cache.
- This provider does not count cached input against the input limit. It still charges for it, at the cached price.
- Prices are dollars per **million** tokens.
- The limits are per **minute**. `tokens_per_minute` returns per minute. `first_limit` returns its rate per **second**, so divide the limit by 60.
- A limit that a call uses none of is never full, so `first_limit` skips it. A fully cached call uses none of the input limit. Every call uses one request, so there is always an answer: a call with no tokens returns `("rpm", limits.rpm / 60)`.
- If two limits fill at the same rate, return the first in this order: `rpm`, `itpm`, `otpm`.
- Return exact numbers. Do not round.

**You are done when** the check says all tests passed. You will have found that Spoke's smallest number of tokens, the output, is what breaks first.

## Optional: try it on a real model

`main.py` sends one question to your configured model, reads the real token counts and time taken, then runs your functions for 40 shops. Run it with `lab run build-estimator`. The prices and limits in it are placeholders: put your provider's in.
