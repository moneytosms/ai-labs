# Warm-up: put the question at the end

Each time Spoke's app calls the model, it sends a list of messages: everything said so far, then the new question. Write the function that makes that list, in `messages.py`.

`build_messages(history, question)` returns a **new** list: the messages in `history`, followed by one more, `{"role": "user", "content": question}`. `history` itself stays as it was.

The same shape with numbers:

```python
old = [1, 2]
new = old + [3]  # new is [1, 2, 3], old is still [1, 2]
```

**Success:** press Check (or run `lab check first-message`) and see `3 passed`.
