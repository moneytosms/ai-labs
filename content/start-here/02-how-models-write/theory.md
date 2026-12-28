A mechanic at Spoke asks the new assistant, "How tight should this wheel nut be?" The answer comes back in a second, in clear, friendly sentences. It gives a number. Is the number right?

To judge that, you need to know how the sentences got there. A **model** is a program whose behaviour comes from numbers learned from examples. The kind that writes text does one job: given some text, guess what comes next.

## One piece at a time

It picks a piece, adds it to the text, and reads the longer text to pick the next. A whole reply is this loop, hundreds of times over.

The pieces are called **tokens**. A token is often a whole short word, and longer or rarer words are split into parts. In this lesson we pretend one word is one token.

[[scene: tokens]]

## Learning from examples

Where does the guess come from? The simplest way is to count. Read a pile of repair notes and write down which word came after which.

```
"replace the brake pads"
"check the brake cable"
"replace the brake pads"
```

After `brake`, we saw `pads` twice and `cable` once. That small table is already a model, and you can build it.

[[exercise: count-pairs]]

## From counts to a choice

Counts become **chances**: divide each by the total. After `brake`, `pads` gets 2 out of 3 and `cable` gets 1 out of 3.

<details class="predict"><summary>Predict: if the program always takes the likeliest word, can it ever write "check the brake cable"?</summary>

No. After `brake` it takes `pads` every time, so `cable` never appears after it. To get any variety, the program has to pick by chance: `pads` most of the time, `cable` sometimes.

</details>

So the program draws a random number from 0 up to 1, and each word owns a share of that line. In your code the random number is handed in from outside. A test can then hand in 0.9 and know exactly which word must come out.

Here is that loop on the nine repair notes that come with your generator:

[[scene: write-loop]]

[[exercise: next-word]]

## The dial

Sometimes you want the safe answer every time, such as for a torque setting. Sometimes you want variety, such as ten ideas for a shop poster. **Temperature** is the dial for that.

[[scene: dial]]

Low temperature makes the favorite even more of a favorite. High temperature evens the chances out. At 1 they stay as counted. The dial changes how picks are made, never what was learned.

[[exercise: turn-the-dial]]

You have now built a tiny text generator, with no AI service involved. Run `lab run turn-the-dial` and read what it writes at each setting.

## What real models do differently

The loop is the same: guess, pick, add, repeat. The guessing is far better, for two reasons.

- **They learn from vast amounts of text**, not three repair notes. What they learn is stored as billions of numbers, not as a table of pairs.
- **They look at much more context.** Your generator sees only the last word, so after `the` it cannot know whether you meant brakes or wheels. A real model can use thousands of earlier words at once. **Context** is that visible text.

## Why it can be sure and wrong

The model was trained to produce text that is likely. "Tighten it to 40" is a very likely shape of sentence, whatever the right number is. Nothing in the loop looks anything up.

[[scene: shop-facts]]

It also knows nothing about your shop: your prices, your stock, today's bookings. None of that was in the text it learned from. If the model should use it, your program has to put it into the context.

So treat the mechanic's number as a good guess until it is checked against the manual.

## Where it breaks

- **Fluent is read as correct.** People trust a smooth sentence. Numbers, part names and prices need a source.
- **Temperature 0 as a truth switch.** It only picks the favorite. A wrong favorite comes out wrong every time.
- **Expecting memory.** Text that is not in the context, and was not in training, is not there to use.
- **Dead ends in your toy.** A word never followed by anything has no next word, so the sentence stops. Real models learn a special "stop here" token to end a reply.
