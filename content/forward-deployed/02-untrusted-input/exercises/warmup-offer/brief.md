# Warm-up: put the email away

The agent has some tools. Some of them are **outbound**: they can send data somewhere else. Once the agent has read an outsider's text, we say it is **tainted**, and it may no longer be offered those.

Write `offered` in `offer.py`. Return the tool names, sorted. If `tainted` is true, leave out every name that is in `outbound`.

```python
offered(["send_email", "lookup"], {"send_email"}, True)  # ["lookup"]
offered(["send_email", "lookup"], {"send_email"}, False)  # ["lookup", "send_email"]
```

**Success:** 2 tests pass.
