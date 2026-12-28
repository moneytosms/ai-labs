# If you can't measure it, you can't change it safely

Someone at Spoke made the assistant's prompt friendlier, tried five questions and shipped it. A week later a shop manager found it telling customers that opened brake pads could be returned. They cannot.

[[scene: friendly-prompt]]

Trying a few questions is how everyone starts. It cannot see what you did not try.

## An exam for your assistant

So write the questions down, with what a good answer must contain. Run all of them after every change. That is an **eval**.

[[scene: eval-parts]]

Each question is a **case**. The thing that marks the answer is a **grader**. The simplest one is a line of Python: is the word we expect in the answer?

```python
case = {"question": "Can I return opened brake pads?", "expect": "no"}
```

Write it now.

[[exercise: first-grader]]

The best cases come from real complaints. 20 to 50 of them is a useful start. Include some where the right answer is no, or an assistant that always says yes will look great.

## Marks by subject

Give every case a **category**, such as refunds or stock. A school report gives a mark for each subject, not one mark for everything, and for the same reason.

[[exercise: build-score]]

## Compare with last time

Is 82% good? You cannot tell. Keep the marks of the version you use today. That is the **baseline**, and every new version is compared with it.

<details class="predict"><summary>Predict: a new prompt scores 26 of 30 against a baseline of 23 of 30. Do you ship it?</summary>

Not yet. One category can fall while the total rises, and a wrong refund answer may cost more than several better stock answers are worth.

</details>

[[scene: per-category]]

A category that got worse is a **regression**. One is enough to stop and look.

[[exercise: build-eval]]

## One answer can flip

The same model, asked the same thing twice, can answer differently.

[[scene: noise]]

So when a small category drops by one, read that case before blaming the prompt. Run it a few times. Adding more cases makes one flip matter less.

## Graders make mistakes too

Your warm-up grader has a hole. Expect "refundable", and it also passes "**not** refundable", because one is inside the other.

[[scene: flattering-grader]]

Read a grader as suspiciously as you read the model.

## When code cannot decide

Code can check a price or a yes. It cannot easily check whether an answer is polite. For that you can ask a second model, the **judge**, with written instructions for what passes.

[[scene: pick-a-grader]]

A judge is one more model, so test it. Mark some answers yourself and count how often it agrees with you.

[[scene: check-judge]]

Judges can have a habit, called a bias. Shown two answers, many favour whichever came first. So ask twice with the order swapped, and count a win only if the same answer wins both times.

## Where it breaks

- **Crashed cases vanish.** Skip them and the version that crashes most looks best. A crash is a fail.
- **The exam goes stale.** Customers start asking about e-bike batteries and no case does. Add every new failure.
- **You study for the exam.** Edit the prompt until all cases pass and it may only know those cases. Keep some hidden.
- **The baseline slides.** If each slightly worse run becomes the new baseline, quality falls with every check passing.

Spoke's own graders say everything is fine. Customers disagree.

[[exercise: debug-grader]]
