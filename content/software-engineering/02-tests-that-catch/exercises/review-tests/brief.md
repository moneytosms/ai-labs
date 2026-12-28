An agent wrote `test_invoice.py` for the invoice rules. Every test passes and coverage looks
good. Some of these tests would still pass if the code were badly wrong, or fail when nothing
is wrong.

Review the test file without running it. `invoice.py` is there to read; it is not what you are
reviewing and has no planted flaws.

[[scene: would-it-fail]]

A worked example, not from this file:

```python
def test_invoice():
    assert invoice_total([part(100)]) is not None
```

Finding: "Any invoice passes, even a total of zero, because only its existence is checked."

There are five flawed tests. Record a finding for each in `answer.toml` in your workspace:

```toml
[[finding]]
file = "test_invoice.py"
line = 12
why = "Which broken code would still pass this, or what makes it fail for no reason."
```

For each test ask: what change to `invoice_total` would turn it red?

A finding matches a planted flaw when its file is `test_invoice.py`, its line is inside the
flawed test, and its `why` is a full sentence. Up to two findings may match nothing.

Run `lab check software-engineering/02-tests-that-catch/review-tests` to see how many you have
found. You are done when it says **5 of 5 flaws found**.
