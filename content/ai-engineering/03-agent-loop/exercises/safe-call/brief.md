# When a call goes wrong

`run_call(tools, call)` in `calls.py` already works when everything is fine. It returns the text for `content`. Teach it to survive when things are not fine.

In each case, return a string that starts with `error:` and says what happened. Never let an exception out.

| Problem | The message must mention |
|---|---|
| no tool has that name | the name |
| `arguments` is missing, `null`, not valid JSON, or not a JSON object | that it is the arguments |
| `arguments` names a parameter the tool does not take | that parameter's name |
| the tool raises | the exception's message |

The `arguments` key can be missing from the call altogether, not only hold a bad value. Handle that too.

One guard, as an example of the shape:

```python
try:
    age = int(text)
except ValueError as e:
    return f"error: age is not a number: {e}"
```

`json.loads` raises `ValueError` for bad JSON and `TypeError` when given `None`. A tool given a parameter it does not take raises `TypeError`, and its message names the parameter.

A tool that returns a string should be passed through as it is. That part is done.

**Done** when every test passes.
