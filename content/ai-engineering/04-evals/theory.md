# If you can't measure it, you can't change it safely

Someone at Spoke made the assistant's prompt friendlier, tried five questions and shipped it. A week later a shop manager found it telling customers that opened brake pads could be returned. They cannot.

[[scene: friendly-prompt]]

Trying a few questions is how everyone starts. It cannot see what you did not try.

## Start with real failures

An **eval** is a set of inputs, a way to grade each output, and a score you can compare.

[[scene: eval-parts]]

Around 20 to 50 cases from real failures is a useful start. Give each a **category**: refunds, stock, booking. Include cases where the right answer is no, or a model that always says yes will look great. Keep them in a file next to the prompt, so a change to one is reviewed beside the other.

## Grade with code first

[[scene: pick-a-grader]]

```python
def grade(case, output):
    return case["expect"] in output.lower()
```

Code graders are fast, free and repeatable. Use them for amounts, ids and valid JSON. Still, read a grader as suspiciously as the model. This one accepts "not refundable" when it expects "refundable".

[[scene: flattering-grader]]

## Compare with a baseline

82% means little alone. Keep the results of the version in production, the **baseline**, and run every change against the same cases.

<details class="predict"><summary>Predict: a new prompt scores 26 of 30 against a baseline of 23 of 30. Do you ship it?</summary>

Not yet. Look per category. One can fall while the total rises, and a wrong refund answer may cost more than several better stock answers are worth.

</details>

[[scene: per-category]]

[[exercise: build-eval]]

## Noise

The same model on the same input can answer differently twice.

[[scene: noise]]

So a small drop is a reason to read the case, not proof of damage. A small gain is not proof of progress. Run cases several times, or add cases where it matters. A strict gate that sometimes fails on chance costs minutes. A loose one passes real bugs.

## Check the judge

A model judge is one more model, with its own mistakes.

[[scene: check-judge]]

Disagreements usually mean the rubric is vague. Check again when the judge's model or prompt changes.

Judges also have biases. Comparing two answers, many favour a position, such as whichever came first. Ask twice with the order swapped, and count a win only if both agree. Some favour longer answers, so look for that in your labels.

## Where it breaks

- **Failed calls vanish.** Skip timeouts and the version that crashes most looks best. A crash is a fail.
- **The set goes stale.** Customers ask about e-bike batteries and no case does. Add every new failure.
- **You tune to the set.** Hold some cases back.
- **The grader is wrong.** Read passing outputs too.
- **The baseline moves.** If each slightly worse run becomes the new baseline, quality slides with every gate passing.

Now find out why Spoke's scores look so good.

[[exercise: debug-grader]]
