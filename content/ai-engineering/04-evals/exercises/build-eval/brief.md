# Catch the category that got worse

`score` is written for you in `evals.py`. Add `find_regressions(baseline, current)`. Both arguments are what `score` returns.

[[scene: eval-flow]]

```python
baseline = {"refunds": {"passed": 9, "total": 10}, "stock": {"passed": 14, "total": 20}}
current  = {"refunds": {"passed": 6, "total": 10}, "stock": {"passed": 20, "total": 20}}
find_regressions(baseline, current)   # ["refunds"]
```

- Return a sorted list of the categories that got worse: a lower pass rate (`passed / total`) than in the baseline. The number of cases may differ between runs.
- A category in the baseline that is missing now counts as worse. A new category does not.
- How much the others improved makes no difference.

**Done** when every test passes. Then, if you have a model set up, `lab run build-eval` tries it for real: the first run saves `baseline.json` (the marks as JSON, a plain-text data format), and later runs tell you what got worse.
