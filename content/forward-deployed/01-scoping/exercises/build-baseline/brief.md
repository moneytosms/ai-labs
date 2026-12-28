# Count the desk, then try a plain rule

The tickets are already tidy (`tickets_clean.csv`, read for you by `load()`). Before anyone talks about models, find out where the minutes go and how far a simple word rule gets.

[[scene: brief-numbers]]

Write the four functions in `baseline.py`, one at a time, top to bottom.

- `totals(tickets)`: `{category: (ticket_count, total_minutes)}`.
- `classify(message)`: a category matches if any of its `KEYWORDS` appears in the message as a **whole word or phrase**, ignoring case. Return the category if exactly one matches. Return `None` if none or several do.
- `score(tickets)`: `(coverage, accuracy)`. **Coverage** is the share of all tickets where `classify` gives an answer. **Accuracy** is the share of right answers among tickets that got an answer **and** are not `"unlabelled"` (with no label, you cannot mark it). If there is nothing to divide by, use `0.0`.
- `best_target(tickets)`: the category with the most total minutes, never `"unlabelled"` and never `"complaint"` (Spoke always sends complaints to a person). On a tie, the first alphabetically.

## Small examples of the tools

The same shape as `totals`, counting letters:

```python
seen = {}
for letter in "abba":
    count, length = seen.get(letter, (0, 0))
    seen[letter] = (count + 1, length + 1)
# {"a": (2, 2), "b": (2, 2)}
```

Whole-word search: `re.search(pattern, text, flags)` finds the pattern anywhere in `text`, or returns `None`; `\b` matches a word edge, so `\bbook\b` skips "Facebook":

```python
import re

re.search(r"\bbook\b", "Can I Book?", re.IGNORECASE)  # found
re.search(r"\bbook\b", "on Facebook", re.IGNORECASE)  # None
```

**Success:** all tests pass. Then run `python -c "import baseline as b; t = b.load(); print(b.totals(t), b.score(t), b.best_target(t))"`. Is the most common category the one you would pick?

`main.py` is optional. It asks a real model to label the same tickets so you can compare it with your rule: `lab run build-baseline`.
