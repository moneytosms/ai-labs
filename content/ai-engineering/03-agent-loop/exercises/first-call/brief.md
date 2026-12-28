# Warm-up: answer one tool call

The model has asked for a tool. Run it and write the reply, in `calls.py`.

Here is the same shape with another function:

```python
import json

def greet(name):
    return {"hello": name}

arguments = json.loads('{"name": "Asha"}')   # text becomes a dict
result = greet(**arguments)                  # same as greet(name="Asha")
text = json.dumps(result)                    # back to text
```

`answer_call(tools, call)` gets:

- `tools`: a dict from a name to a function, such as `{"check_stock": check_stock}`
- `call`: the tool call shown in the lesson

The first lines are written for you. Run the tool and return this message:

```python
{"role": "tool", "tool_call_id": <the call's id>, "content": <the result as JSON text>}
```

**Done** when the check says both tests passed.
