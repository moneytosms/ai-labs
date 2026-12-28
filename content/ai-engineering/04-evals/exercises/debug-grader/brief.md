# Fix graders that flatter the model

Spoke's eval says the new prompt is the best yet. Customers disagree. The graders in `graders.py` are the suspects: each of the four functions has one bug.

What each one should do:

- `states_refund(output, refundable)`: `True` only if the answer states the expected verdict. `refundable=True` expects "refundable". `False` expects a refusal: "not refundable", "non-refundable" or "isn't refundable". An answer that says neither fails both ways. Answers never contain both.
- `pass_rate(cases, answer, grade)`: the share of all cases that pass. A case that raises did not pass.
- `compare(question, baseline, candidate, judge)`: `judge(question, first, second)` returns `"first"`, `"second"` or `"tie"`, and it tends to favour one position. Return `"candidate"` or `"baseline"` only if that answer wins wherever it is shown. Otherwise return `"tie"`.
- `states_amount(output, expected)`: `True` if the expected number appears in the answer. Writing it with or without thousands commas makes no difference. `expected` is a string that may itself be written with or without commas, such as `"1200"` or `"1,200"`.
