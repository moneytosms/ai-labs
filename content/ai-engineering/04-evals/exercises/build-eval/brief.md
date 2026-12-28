# Build an eval that compares to a baseline

Spoke wants every prompt change checked before it ships. Write two functions in `evals.py`.

[[scene: eval-flow]]

`score(cases, answer, grade)`

- Each case is a dict with at least `category`, `question` and `expect`.
- `answer(question)` returns the assistant's text. `grade(case, output)` returns `True` or `False`.
- Return `{category: {"passed": n, "total": n}}`.
- If `answer` or `grade` raises, that case failed. The run carries on.

`find_regressions(baseline, current)`

- Both arguments are results from `score`.
- Return a sorted list of the categories that got worse: a lower pass rate than in the baseline. The number of cases may differ between runs.
- A category in the baseline with no cases now counts as worse. A new category does not.
- One worse category is enough to report, however much the others improved.

`main.py` uses them with a real model: `lab run build-eval`. The first run saves `baseline.json`. Later runs exit with an error if a category got worse.
