An agent wrote `test_invoice.py` for the invoice rules. Every test passes and coverage looks
good. Some of these tests would still pass if the code were badly wrong, or fail when nothing
is wrong.

Review the test file without running it. `invoice.py` is there to read; it is not what you are
reviewing and has no planted flaws.

[[scene: would-it-fail]]

There are five flawed tests. Record a finding for each in `answer.toml` (or mark the line in
the browser):

```toml
[[finding]]
file = "test_invoice.py"
line = 12
why = "Which broken code would still pass this, or what makes it fail for no reason."
```

For each test ask: what change to `invoice_total` would turn it red? You pass when every
planted flaw has a finding on one of its lines with a reason. At most two findings may match
nothing.
