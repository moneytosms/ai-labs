# Score each category

One grader marks one answer. Now mark the whole exam, subject by subject, in `evals.py`.

[[scene: score-steps]]

`score(cases, answer, grade)` gets:

- `cases`: a list of dicts, each with `category`, `question` and `expect`
- `answer(question)`: returns the assistant's text
- `grade(case, output)`: returns `True` or `False`. Your warm-up took `(output, expected)`. This one takes `(case, output)`: the case first, then the answer text

It returns how many passed, and how many there were, in each category:

```python
cases = [
    {"category": "refunds", "question": "Opened pads?", "expect": "no"},
    {"category": "prices",  "question": "Tube repair?", "expect": "250"},
    {"category": "refunds", "question": "Unopened bell?", "expect": "yes"},
]
# if the assistant gets only the bell wrong:
{"refunds": {"passed": 1, "total": 2}, "prices": {"passed": 1, "total": 1}}
```

If `answer` or `grade` raises an exception, that case failed. It still counts in `total`, and the run carries on.

**Done** when every test passes.
