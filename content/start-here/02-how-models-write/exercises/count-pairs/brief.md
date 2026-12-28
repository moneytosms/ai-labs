Teach the computer which word tends to follow which.

In `pairs.py`, finish `count_pairs(notes)`. For each note, count every pair of neighboring words.

```python
count_pairs(["check the brake", "check the chain"])
# {"check": {"the": 2}, "the": {"brake": 1, "chain": 1}}
```

Read it as: after `check` we saw `the` twice. After `the` we saw `brake` once and `chain` once.

The last word of one note and the first word of the next are **not** neighbors. The words are already lowercase, with no punctuation.
