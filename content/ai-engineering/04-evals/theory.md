# If you can't measure it, you can't change it safely

Someone at Spoke "improved" the assistant's prompt to make it friendlier. They tried five questions, liked the answers and shipped it. A week later a shop manager noticed it was telling customers that opened brake pads could be returned. They cannot.

Nobody was careless. Trying a few questions is how everyone starts. It just cannot see what you did not try.

## Start with real failures

An **eval** is a set of inputs, a way to grade each output, and a score you can compare. You do not need thousands of cases. Around 20 to 50 taken from real failures is a useful start: the complaint about brake pads, the question it misread last month, the one a mechanic phrased oddly.

Give every case a **category**: refunds, stock, booking. Include cases where the right answer is no, or an eval will reward a model that always says yes.

## Grade with code first

```python
def grade(case, output):
    return case["expect"] in output.lower()
```

Code graders are fast, free and give the same verdict every time. Use them for amounts, ids, a required phrase, valid JSON, or which tool was called. But read them as suspiciously as the model: the one above accepts "not refundable" when it expects "refundable". A broken grader is worse than none, because you believe it.

Some qualities, such as tone or whether a summary is faithful, do not reduce to code. A second model can judge those against a written rubric.

## Compare with a baseline

A score of 82% means little alone. Keep the results of the version in production, the **baseline**, and run each change against the same cases.

![Scores per category for baseline and new version: the average rises while refunds fall](assets/categories.svg)

<details class="predict"><summary>Predict: the new prompt scores 85% against a baseline of 80%. Do you ship it?</summary>

Not yet. Look per category. Stock questions can rise from 70% to 100% while refunds fall from 90% to 60%, and the total still goes up. Wrong refund answers cost more than the stock gain is worth.

Fail the run if any category drops, then decide with the failing cases in front of you.

</details>

[[exercise: build-eval]]

## Noise

Run the same model on the same input twice and you may get two different answers. With 10 cases in a category, one flip is 10 points. So a small drop is a reason to read the case, not proof of damage, and a small gain is not proof of progress.

Run each case several times, or add cases to the categories that matter. A strict gate will sometimes fail on chance. That costs you a few minutes of reading. A tolerance wide enough to never do that will also wave through real bugs.

## Check the judge

A model judge is one more model. Label 30 or so outputs yourself, run the judge on them and count how often you agree. Read the disagreements: usually the rubric is vague. Do this again when you change the judge's model or prompt.

Judges have biases you can test for. When comparing two answers, many favour a position, such as whichever came first. Ask twice with the order swapped, and count a win only if both runs agree. They can also favour longer answers, so check for that in your labels.

## Where it breaks

- **Failed calls vanish.** A timeout is skipped, the score is taken over the rest, and the version that crashes most looks best. A crash is a fail.
- **The set goes stale.** Customers start asking about e-bike batteries and no case does. Add every new failure.
- **You tune to the set.** Edit the prompt until all 30 pass and you may only have taught it those 30. Hold some cases back.
- **The grader is wrong.** A sudden jump deserves the same suspicion as a sudden drop. Read passing outputs too.
- **The baseline moves.** If each slightly worse run becomes the new baseline, quality slides with every gate passing.

[[exercise: debug-grader]]
