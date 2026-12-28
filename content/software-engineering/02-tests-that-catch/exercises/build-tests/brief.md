`invoice.py` is correct today. Your job is to keep it that way: write checks in
`invoice_checks.py` that would fail if someone broke it.

The rules are in the docstring of `invoice_total`. Test the rules, not the code. Work out each
expected number yourself, from the rule, before you assert it.

[[scene: grading]]

`invoice_checks.py` starts with two finished examples. Copy their shape:

1. Pick one rule. Say "labour costs $15.00 for every quarter hour started".
2. Pick an input where a mistake would show.
3. Work out the answer on paper, in cents.
4. Call `invoice_total` and `assert` that one value.

The second example uses `pytest.raises`: the check passes only if that call raises
`ValueError`.

A check is a function named `check_something(invoice_total)`. Call the function you are given,
not one you imported.

The grader runs your checks against the correct version, where all of them must pass, and
against six versions that each contain one plausible bug. Every bug must make at least one of
your checks fail. The examples already catch one of the six. When one survives, you are told
what a customer would notice, not where the bug is.

Each failed line is a bug that got past your checks. At the start, 5 of the 6 bugs get through,
so the check shows 2 passed, 5 failed. Add as many checks as you need.

You are done when the check shows **7 passed**: the correct code and all six bugs caught.
