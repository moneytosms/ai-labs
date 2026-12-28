# Warm-up: worth another try?

A request to the model failed. Your code must decide whether sending it again could help.

In `retry.py`, finish `should_retry(status)`. It gets the HTTP status code of a failed reply and returns `True` or `False`.

- `429` (too many requests) and codes from `500` up (the server's side went wrong) can pass with time: `True`.
- Other codes, such as `400` (your request is malformed) or `401` (bad API key: the secret that tells the provider who you are is wrong or missing), will fail the same way again: `False`.

**You are done when** the check says all tests passed.
