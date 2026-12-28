# Tests that catch

Spoke's billing has 95% coverage and a green suite. A mechanic still noticed that a repair
which ran five minutes past the hour was billed as exactly one hour.

[[scene: run-or-checked]]

<details class="predict"><summary>Predict: a test calls every function in a module and asserts nothing. What coverage does it report?</summary>

Potentially 100%. Coverage records which lines ran. It does not know whether anyone looked at
the result. Such a test fails only if something raises.

</details>

An uncovered line is certainly untested. A covered line is only possibly tested. So do not ask
"did this run?" Ask **"which bug would turn this test red?"**

## Break the code on purpose

Flip `>=` to `>`, delete a check, and see whether any test fails. This is mutation testing. A
mutant that survives is a bug your suite would ship.

[[scene: same-check]]

## Boundaries

For every "at least", "up to" or "per started unit", test the edge and one step past it. Zero,
one, empty and "exactly half a cent" are edges too.

Halves deserve care. Python's `round()` sends an exact half to the nearest even number, while
money rules often say half up. The two agree on some halves, so try more than one.

[[scene: half-a-cent]]

[[scene: on-the-edge]]

## Properties

Some statements hold for every input: a discount never raises the total, calling twice gives
the same answer, the input is left alone. Tools such as Hypothesis generate the inputs for you.

[[scene: always-true]]

## Regressions

[[scene: regression]]

A test you have never seen fail might not be able to.

## Expected values and errors

Write `assert tax == 5`, worked out by hand from the rule. A test that recomputes the formula
agrees with the code even when both are wrong.

`pytest.raises(Exception)` passes on a typo in the test. Name the type you expect.

[[exercise: build-tests]]

## Who wrote the tests?

<details class="predict"><summary>Predict: you ask the model that wrote a function to write its tests. The function has a logic bug. What do the tests tend to say?</summary>

That the bug is correct. A 2024 study found LLM-written assertions tend to capture what the
code does rather than what it was meant to do.

</details>

[[scene: blind-spot]]

A second opinion has to come from somewhere else: the requirement, a worked example from the
accountant, a bug report. Ask a model for more cases, then check each expected value yourself.

## Mocks

A mock returns what you told it to. Mock the slow or external edge and assert on what your
code did with it.

[[scene: mock-the-edge]]

## Shared state

[[scene: shared-record]]

Give each test its own data. Then order cannot matter and a failure points at the right place.

[[exercise: review-tests]]

## Where it breaks

- **The rule itself can be wrong or vague.** Tests faithfully enforce a misunderstanding.
  Writing the boundary case often exposes the question to ask.
- **Coverage targets get gamed.** Demand 90% and you get calls without assertions.
- **Over-specified tests** break on every refactor, people stop reading the failures, then
  delete the tests. Assert behavior, not how it was done.
- **Mutation testing is slow** on large codebases, and some mutants change nothing observable.
  Use it where a wrong answer costs money.
- **Green is not proof.** Tests only cover the cases you thought of.
