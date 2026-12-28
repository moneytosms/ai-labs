# Keep secrets out of the log

Soon every tool call gets written to a log. Logs are read by many people and kept for a long time, so a password or API key must never land in one. Blanking it out is called **redacting**.

Write `redact(value, secrets)` in `redact.py`. `value` may be a string, or a dict or list that holds more of these, many layers deep. Return a copy with every secret replaced by `[redacted]`. Leave numbers and other things as they are. Ignore empty strings in `secrets`, and do not change the original.

## The shape to copy

A **recursive** function calls itself on each piece inside its input, so one piece of code works at any depth. It stops at pieces that are not lists or dicts. This one uppercases every string:

```python
def shout(value):
    if isinstance(value, str):
        return value.upper()
    if isinstance(value, list):
        return [shout(item) for item in value]
    if isinstance(value, dict):
        return {key: shout(item) for key, item in value.items()}
    return value
```

Three calls, on different data:

```python
shout(["hi", ["yo"]])  # a list: call shout on "hi", then on ["yo"]
shout("hi")            # a string: returns "HI"
shout(["yo"])          # a list again: call shout on "yo", returns ["YO"]
```

For strings, `"a-key-b".replace("key", "***")` gives `"a-***-b"`.

**Success:** 4 tests pass.
