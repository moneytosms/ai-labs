The stock service answers with JSON text, like this:

```
{"part": "inner-tube", "shop": "north", "in_stock": 14}
```

In `reply.py`, write `read_count(text)`. It takes that text and returns the value of `in_stock` as a number. Nothing is sent over the network here.

Python's `json` module has `json.loads(text)`, which turns JSON text into a dictionary you can look things up in.
