# Warm-up: count the shared words

The simplest search asks of each piece of a manual: how many words of the question are in it? Write that count in `shared.py`.

`shared_words(question, text)` returns how many **different** words are in both. `tokenize` is given: it turns a text into a list of lowercase words.

Python's sets do the work. A set holds each thing once, and `&` keeps what two sets have in common:

```python
set(["a", "b", "b"])  # {"a", "b"}
{"a", "b"} & {"b", "c"}  # {"b"}
len({"b"})  # 1
```

**Success:** Check shows `3 passed`.
