# Capacity and cost: estimate before you build

Spoke's assistant answers questions in one bike shop. On Monday it goes live in 40. Will it cope, and what will the bill be?

You can answer before Monday with a little multiplication. The answer will be rough. It only has to tell "fine" from "ten times too big".

## Start with people

Count people and their habits, not computers. Write every number down, even the guesses.

- 40 shops x 5 staff = 200 people
- 200 people x 30 questions a day = 6,000 questions
- 6,000 questions x 2 = 12,000 **model calls** a day

A question takes 2 calls here: one where the model asks your code to look something up, and one where it writes the answer.

12,000 calls over a 10 hour day is one call every 3 seconds, or 0.33 a second. Your first exercise is that last step.

[[exercise: warmup-rate]]

## The busy stretch

People do not arrive evenly. On Monday morning every shop opens with bikes waiting. The busiest stretch is the **peak**, and we guess it is 3 times the average.

[[scene: peak]]

## Calls in flight

A call takes a while to answer, here 6 seconds. Until it is answered it is **in flight**, and something in your server is busy waiting for it.

[[scene: in-flight]]

The rule behind the picture is called **Little's law**. When traffic is steady:

```
calls in flight = calls arriving per second x seconds each one takes
```

[[exercise: build-load]]

## Limits

The company that runs the model, the **provider**, accepts only so much from you per minute: so many requests, so many input tokens (what you send) and so many output tokens (what the model writes). These are your **rate limits**. Go over any one and the reply is status 429, "too many requests".

Most of what Spoke sends is the same every time: the instructions and the list of tools. A provider can remember that unchanging start of a prompt. It is called **cached input**. Re-reading it is cheaper, and on most Claude models it does not count against the input limit. Check your own provider.

So say each call sends 5,000 input tokens, 4,000 of them cached, and gets 500 back. Spoke may make 80 requests, with 100,000 fresh input tokens and 20,000 output tokens, each minute.

<details class="predict"><summary>Predict: at 60 calls a minute, which of the three limits is broken?</summary>

The output limit, although output is the smallest number of tokens. Compare each use with its own limit, not the token counts with each other.

</details>

[[scene: limits]]

## Money

Providers price tokens by the million. With round prices of $3 for fresh input, $0.30 for cached input and $15 for output:

[[scene: bill]]

Open 26 days a month, Spoke makes 312,000 calls, about $3,650. Some providers also charge for storing the cache; this leaves that out.

[[exercise: build-estimator]]

## Which guess matters?

Every number so far is a guess. Double or halve one at a time and see what changes.

| Guess | What it changes |
|---|---|
| How much busier the peak is | The limits, not the bill |
| Questions per person | Both, in step |
| Length of answers | Most of the bill, and the tightest limit |
| How often the cache is used | A cliff |

[[scene: cache-cliff]]

A week of records from the first shop replaces the guesses with real numbers. Check first the one that could change your decision.

## Wait or refuse

When calls arrive faster than the limit allows, you can make them wait in a **queue** or refuse them. A short queue turns a brief rush into a small delay. It cannot create more room.

Watch it with Spoke's numbers. A mechanic will wait about 20 seconds.

[[scene: queue]]

A 429 reply often includes a `retry-after` header: the number of seconds to wait before trying again.

[[exercise: design-rollout]]

## Where it breaks

- **Planning on averages.** A chart by the hour can show 30% of a limit while some minutes are at 150%.
- **One question is not one call.** Each lookup adds a call, and each retry adds another.
- **A cache that silently stops working.** The cache only matches an identical start. Put today's time on the first line and every call pays full price.
- **Launching all at once.** Some providers also limit how fast your use may grow.
- **One shared limit.** One shop running a big job can use up the room for the other 39, unless each shop has its own cap.
- **A monthly spending cap.** It can stop every request until next month. Waiting a minute will not help.
