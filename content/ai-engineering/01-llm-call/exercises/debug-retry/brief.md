# Retries that make things worse

Spoke's app now tries again when the model server is busy. Since then the logs show the same question four times in one request, broken requests sent again and again, and a crash elsewhere because `ask` returned nothing. Fix `retry.py`.

`ask(client, history, question, model)` should behave like this:

| The server answers | `ask` should |
|---|---|
| `200` | return the reply, and add the question and the reply to `history` once each |
| `429`, `500`, `502`, `503`, `504` | wait, then try again |
| any other error, such as `400` or `401` | raise `httpx.HTTPStatusError` at once |

- **How long to wait:** if the response has a `Retry-After` header, that many seconds. Otherwise 1, then 2, then 4.
- **When to stop:** after `max_attempts` requests, raise `httpx.HTTPStatusError`.
- **When it fails:** `history` is left as it was.

`sleep` is a parameter so that the tests can note each wait without really waiting. Call `sleep(seconds)`, not `time.sleep`.

**Success:** Check shows `14 passed`. There are four bugs.
