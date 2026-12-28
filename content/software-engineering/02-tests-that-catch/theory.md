# Tests that catch

A customer left their bike at a Spoke shop. The mechanic worked one hour and five minutes.
The bill said one hour. Spoke's billing had tests, and they all passed.

## A test is a small program

Here is a rule, and a test for it.

```python
def is_late(days):
    return days > 7          # late after more than 7 days

def check_late():
    assert is_late(30) is True
    assert is_late(1) is False
```

`assert` means "this must be true". If it is, nothing happens and the test is **green**. If it
is not, Python raises an error and the test is **red**.

<details class="predict"><summary>Predict: someone changes &gt; to &gt;= by mistake. Does check_late turn red?</summary>

No. With 30 days and 1 day, both versions give the same answers. They differ only at exactly
7 days, and nothing asks about 7.

</details>

That value, where the rule changes its answer, is the **edge**. Bugs like to sit there.

[[exercise: first-check]]

## Green can mean very little

To test a test, break the code on purpose. Change `>=` to `>`, or delete a line, and run the
tests again. The broken copy is a **mutant**. If everything stays green, the tests would let
that bug reach customers.

[[scene: same-check]]

So ask of each test: **which bug would turn it red?**

## Which values to try

For rules with "at least", "up to" or "for every quarter hour started", try the edge and one
step either side.

Rounding has edges too: an amount ending in exactly half a cent. Python's `round()` sends an
exact half to the nearest even number. Money rules often say "half up". They agree on some
halves, so try more than one.

[[scene: half-a-cent]]

## Lines run is not results checked

A tool can record which lines ran during your tests. The share is called **coverage**.

A line that never ran is certainly untested. A line that ran is only possibly tested. The bill
from the start of this lesson shows how.

[[scene: run-or-checked]]

## Expected answers and expected errors

Work the answer out by hand from the rule, then write it down: `assert tax == 5`. If the test
repeats the code's formula, the two agree even when both are wrong.

Some rules say a call must fail. `pytest`, the tool that runs these tests, has a way to say
"this block must raise this error":

```python
with pytest.raises(ValueError):
    invoice_total([{"qty": 0, "unit_cents": 100}])
```

Name the exact error. `pytest.raises(Exception)` also passes when the test has a typo.

Now use all of it on Spoke's invoices.

[[exercise: build-tests]]

## Two more habits

**State what must always hold.** A discount never raises a total. Printing a bill twice gives
the same figure. A test can try many inputs against such a rule.

**Turn every real bug into a test**, before fixing it, and watch that test fail once. A test you
have never seen red might not be able to turn red.

## Who wrote the tests?

<details class="predict"><summary>Predict: you ask the model that wrote a function to write its tests. The function has a bug. What do the tests tend to say?</summary>

That the bug is correct. A 2024 study found that tests written by language models tend to
record what the code does, not what it was meant to do.

</details>

[[scene: blind-spot]]

A second opinion comes from somewhere else: the written rule, the accountant's example, a
customer's complaint.

## Stand-ins and leftovers

Tests should not charge real cards, so they use a **mock**: a stand-in that answers whatever
you told it to. Checking that answer only checks your own setup. Check what your code sent.

[[scene: mock-the-edge]]

Tests can also leak into each other.

[[scene: shared-record]]

Give each test its own data.

[[exercise: review-tests]]

## Where it breaks

- **The rule itself can be wrong or vague.** Tests then enforce the mistake. Writing the edge
  case often shows you the question to ask.
- **Coverage targets get gamed.** Demand 90% and you get calls with no asserts.
- **Tests tied to how the code is written** break on every tidy-up, and people delete them.
  Check what comes out, not how.
- **Breaking code on purpose is slow** on big projects (the name for it is mutation testing). Use it where a wrong answer costs money.
- **Green is not proof.** Tests only cover the cases you thought of.
