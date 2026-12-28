# Tests that catch

Spoke's billing has 95% test coverage and a green suite. A mechanic still noticed that a
repair which ran five minutes past the hour was billed as exactly one hour. The line that
computes labour was covered. Nothing ever checked what it computed.

<details class="predict"><summary>Predict: a test calls every function in a module and asserts nothing. What coverage does it report?</summary>

Potentially 100%. Coverage records which lines ran. It does not know whether anyone looked at
the result. Such a test fails only if something raises.

</details>

Coverage is still useful in one direction: an uncovered line is certainly untested. A covered
line is only possibly tested. So do not ask "did this run?" Ask **"which bug would turn this
test red?"** If you cannot name one, the test is decoration.

You can ask that mechanically. Break the code on purpose, flip `>=` to `>`, delete a check,
and see whether any test fails. This is mutation testing, and a mutant that survives is a bug
your suite would ship.

[[scene: same-check]]

## Where bugs live

**Boundaries.** For every "at least", "up to" or "per started unit" in a rule, test the value
on the edge and one step past it. Zero, one, empty and "exactly half a cent" are edges too.

**Properties.** Some statements hold for every input: a discount never raises the total,
adding a line never lowers it, calling twice gives the same answer, the input is left alone.
One property can cover cases you would not think to write. Tools such as Hypothesis generate
the inputs for you.

**Regressions.** When a real bug appears, first write a test that fails because of it, then
fix the code. You have proof the test can fail, and the bug cannot quietly return.

**Expected values from outside the code.** Write `assert tax == 5`, worked out by hand from
the rule. If the test recomputes the formula, it agrees with the code by construction,
including when both are wrong.

**Exact failures.** `pytest.raises(Exception)` passes on a typo in the test. Name the type
you expect.

[[exercise: build-tests]]

## Who wrote the tests?

<details class="predict"><summary>Predict: you ask the model that wrote a function to write its tests. The function has a logic bug. What do the tests tend to say?</summary>

That the bug is correct. A 2024 study found LLM-written assertions tend to capture what the
code does rather than what it was meant to do.

</details>

[[scene: shared-blind-spot]]

A test is a second opinion only if it comes from somewhere else: the requirement, a worked
example from the accountant, a bug report. Ask a model for more cases by all means. Give it
the rules, check each expected value yourself, and see the test fail once.

Mocks deserve the same suspicion. A mock returns what you told it to. Asserting on that value
tests your setup. Mock the slow or external edge, such as the payment provider, and assert on
what your code did with it.

Watch for state shared between tests too. If one test fills a list that another reads, the
suite's result depends on order, and a failure points at the wrong place.

[[exercise: review-tests]]

## Where it breaks

- **The rule itself can be wrong or vague.** Tests faithfully enforce a misunderstanding.
  Writing the boundary case often exposes the question to ask.
- **Coverage targets get gamed.** Demand 90% and you get calls without assertions.
- **Over-specified tests** break on every refactor, people stop reading the failures, then
  delete the tests. Assert behavior, not how it was done.
- **Mutation testing is slow** on large codebases, and some mutants change nothing observable.
  Use it on code where a wrong answer costs money.
- **Green is not proof.** Tests show the presence of the cases you thought of, nothing more.
