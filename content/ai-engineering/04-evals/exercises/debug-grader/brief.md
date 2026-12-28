# Fix graders that flatter the model

Spoke's eval says the new prompt is the best yet. Customers disagree. A debug exercise is code that runs but gives wrong answers. The graders in `graders.py` are the suspects. The four functions hide five bugs between them.

Fix one function at a time: run the check, read the first failure, change the code, run it again.

Two of them use `re`, Python's pattern matching. You can leave those patterns alone. The line in `states_amount` collects every number in the answer, so `"Pay 1,200 now"` gives `["1,200"]`. Plain string methods are enough for every fix.

What each one should do:

- `states_refund(output, refundable)`: `True` only if the answer states the expected verdict. `refundable=True` expects "refundable". `False` expects a refusal: "not refundable", "non-refundable" or "isn't refundable". An answer that says neither fails both ways. Answers never contain both.
- `pass_rate(cases, answer, grade)`: the share of all cases that pass. A case that raises did not pass.
- `compare(question, baseline, candidate, judge)`: `judge(question, first, second)` returns `"first"`, `"second"` or `"tie"`, and it tends to favour one position. Return `"candidate"` or `"baseline"` only if that answer wins wherever it is shown. Otherwise return `"tie"`.
- `states_amount(output, expected)`: `True` if the expected number appears in the answer. Writing it with or without thousands commas makes no difference. `expected` is a string that may itself be written with or without commas, such as `"1200"` or `"1,200"`.

**Done** when all 16 tests pass.
