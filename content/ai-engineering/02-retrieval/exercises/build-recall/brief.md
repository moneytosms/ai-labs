# Score a search

Before improving a search you need a number that says how good it is. Write it in `recall.py`.

A **case** is one question someone already checked by hand:

```python
{"found": ["b", "a", "c"], "relevant": ["a", "d"]}
```

`found` is what the search returned, best first. `relevant` is what it should have found.

For `k = 2`, only the first two of `found` count: `["b", "a"]`. Of the two relevant ids, one (`a`) is there. So this case scores 1 out of 2, which is `0.5`.

`recall_at_k(cases, k)` returns the average of that share over all cases. `found[:k]` gives the first `k` items.

**Success:** Check shows `4 passed`.
