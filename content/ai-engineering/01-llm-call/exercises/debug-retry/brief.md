# Retries that make things worse

The assistant now retries when the model server is busy. Since then the logs show the same question sent four times in one request, bad requests hammering the server, and a crash in unrelated code that received `None`. Fix `retry.py`.

`ask(client, history, question, model, max_attempts=4, sleep=time.sleep)` should:

- Send `history` plus the question to `chat/completions` and return the reply.
- On success, add the question and the reply to `history`, once each. On failure, leave `history` as it was.
- Retry only `429`, `500`, `502`, `503` and `504`. Any other error status raises `httpx.HTTPStatusError` immediately.
- Before a retry, wait the number of seconds in the `Retry-After` header. This server only sends seconds. Without the header, wait 1, then 2, then 4.
- Make at most `max_attempts` requests. If all fail, raise `httpx.HTTPStatusError`.

Wait by calling `sleep`, so the tests can watch without waiting.
