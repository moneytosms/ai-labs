# Keep secrets out of the log

Soon every tool call gets written to a log. Logs are read by many people and kept for a long time, so a password or API key must never land in one. Blanking it out is called **redacting**.

Write `redact(value, secrets)` in `redact.py`. `value` may be a string, or a dict or list that holds more of these, many layers deep. Return a copy with every secret replaced by `[redacted]`. Leave numbers and other things as they are. Ignore empty strings in `secrets`, and do not change the original.

## The shape to copy

A function that calls itself on each item walks through any depth. This one doubles every number:

```python
def double(value):
    if isinstance(value, list):
        return [double(item) for item in value]
    if isinstance(value, dict):
        return {key: double(item) for key, item in value.items()}
    return value * 2
```

For strings, `"a-key-b".replace("key", "***")` gives `"a-***-b"`.

**Success:** 4 tests pass.
