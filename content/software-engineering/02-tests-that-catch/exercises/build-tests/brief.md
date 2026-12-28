`invoice.py` is correct today. Your job is to keep it that way: write checks in
`invoice_checks.py` that would fail if someone broke it.

The rules are in the docstring of `invoice_total`. Test the rules, not the code. Work out each
expected number yourself, from the rule, before you assert it.

[[scene: grading]]

A check is a function named `check_something(invoice_total)`. Call the function you are given,
not one you imported.

The grader runs your checks against the correct version, where all of them must pass, and
against six versions that each contain one plausible bug. Every bug must make at least one of
your checks fail. When one survives, you are told what a customer would notice, not where the
bug is.
