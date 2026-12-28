It is Monday at Spoke, a chain of bike repair shops. A customer asks the front desk what a tire change on both wheels costs. The screen says 32. The receipt on the wall says 40. Somebody has to fix the program behind that screen, and today that somebody is you.

You already know enough. Functions, lists and dictionaries are all you need.

## How a lab works

Every **lab** here is a small practice job with the same four moves.

1. **Read** the brief. It says what the code should do.
2. **Change** the file in your own editor.
3. **Check** it: press Check in the browser, or run `lab check` with the exercise name.
4. Passed? Done. Not yet? Read what it says and go around again.

Going around again is the normal way through. People who write code for a living see failing checks all day. A failed check costs nothing, breaks nothing and is not a score.

Try the whole loop now on the smallest job we have.

[[exercise: say-hello]]

## What a check really does

A **test** is a small program that checks another program. It calls your function with an input where the right answer is already known, then compares. Here is a whole one:

```python
def test_double():
    assert double(4) == 8
```

`assert` means "this must be true". If `double(4)` gives 8, nothing happens and the test passes. If it gives anything else, the test stops and reports it.

A check runs several tests like this, each with a different input. One input is not enough:

[[scene: lucky]]

<details class="predict"><summary>Predict: <code>double(x)</code> is written as <code>return x + x + x</code>. What will the test above report?</summary>

It calls `double(4)`, gets 12, and wanted 8. You will see `assert 12 == 8`. The left number is what your code gave. The right number is what the test wanted.

</details>

## Reading the message

An **error message** can look like a wall of text. You need three things from it, and the rest can wait.

[[scene: message]]

- **Where**: the name of the test and the line that failed.
- **Expected**: what the right answer is.
- **Got**: what your code gave back.

Here is that `double` example from the first failure to the saved pass.

[[scene: one-round]]

The test names in these labs say what was being tried, and many add a sentence in plain words. Start with the first failure only. Fixing it often fixes the others too.

One message you will meet soon is `NotImplementedError`. It is not your mistake. It is the placeholder in a new file, meaning "nobody has written this yet". Replace that line with your code.

Now use this on the real problem. Do not guess from the code alone. Run the check first and let it tell you what is wrong.

[[exercise: fix-the-price]]

## When you are stuck

Each exercise has three **hints**. The first is a nudge, the second is stronger, the third is nearly the answer. Use them in order, with `lab hint` or the button. Taking a hint is fine. Staring at one line for twenty minutes teaches less.

A good habit before asking for one: say out loud what you expected, and what happened instead. The gap between those two is where the problem lives.

The next job is one you build yourself. A customer's bill is a list of jobs, and each job is a dictionary with a name and a price.

[[exercise: total-the-bill]]

## Where it breaks

- **Passing is not the same as correct.** A check only tries the inputs somebody thought of. Ask yourself what else could arrive: an empty list, zero tires.
- **One easy input hides mistakes.** With 1 tire, "add the tube once" and "add a tube per tire" give the same number.
- **Changing things at random.** It sometimes turns the check green without you knowing why, and the bug comes back. Say what is wrong before you change it.
- **Reading only the last line.** The last line counts the failures. The useful part is higher up, where the two values are.
