# Capacity and cost: estimate before you build

Spoke's assistant works in one shop. Mechanics ask it for torque specs, the front desk asks it about bookings. On Monday it goes live in 40 shops. Will it hold, and what will the bill be?

You can answer this before Monday with arithmetic. The answer will be rough. It only has to be good enough to tell "fine" from "off by ten".

## From habits to requests

Start with people, not servers. State each number, even the guessed ones.

- 40 shops with 5 staff each: 200 users.
- Each asks 30 questions over a 10 hour day: 6,000 questions.
- A question takes 2 model calls (one to pick a tool, one to answer): 12,000 calls.

Spread over 10 hours that is 0.33 calls per second. Nobody arrives that evenly. Monday at 9, every shop opens with a queue of bikes. If the busiest stretch runs at 3 times the average, the **peak** is 1 call per second.

The average sets your bill. The peak sets whether it works.

## Little's law

How many calls are in progress at once? **Little's law** says that in a stable system:

```
in flight = arrival rate x time each one spends inside
```

At 1 call per second and 6 seconds per call, 6 calls are in flight. That is the number of open connections, worker slots or threads you need at peak. If the model slows to 30 seconds, you need 30, with no change in traffic.

## Tokens and limits

Providers limit requests per minute and tokens per minute, often input and output separately. Cross any one and you get HTTP 429.

Say each call sends 5,000 input tokens (instructions, tool definitions, retrieved pages), of which 4,000 are a **cached** prefix, and gets 500 back. Say your account allows 80 requests, 100,000 input tokens and 20,000 output tokens a minute, and cache reads do not count against the input limit. That is true of most Claude models. Check your own provider.

<details class="predict"><summary>Predict: at 60 calls a minute, which limit is hit?</summary>

| Limit | Used at peak | Allowed | Share |
|---|---|---|---|
| Requests | 60 | 80 | 75% |
| Uncached input | 60,000 | 100,000 | 60% |
| Output | 30,000 | 20,000 | **150%** |

Output, the smallest token count, is the one that fails. Compare each use with its own limit, not the token counts with each other.

</details>

![Share of each limit used at peak: requests 75%, input 60%, output 150%](assets/limits.svg)

## Money

Output tokens usually cost several times more than input, and cache reads much less. With round prices of 3, 0.30 and 15 dollars per million (uncached input, cached input, output):

| Part of one call | Tokens | Cost |
|---|---|---|
| Uncached input | 1,000 | $0.0030 |
| Cached input | 4,000 | $0.0012 |
| Output | 500 | $0.0075 |

That is $0.0117 per call, $0.023 per question. At 26 working days, 312,000 calls cost about $3,650 a month. Cache writes can cost extra; this leaves them out.

[[exercise: build-estimator]]

## Which assumption matters

Every input above is a guess. Do not polish them all. Double or halve each one and see which moves the answer across a line.

- Peak factor changes the limits, not the bill.
- Questions per user changes both, in proportion.
- Output length changes most of the bill and the tightest limit.
- The cache is a cliff. If it stops hitting, input counted against the limit goes from 60,000 to 300,000 a minute, five times as much, and the cost per call roughly doubles.

Measure the assumption that could flip your decision. One week of logs from the first shop gives you tokens, calls per question and hit rate.

## Queue or reject

When a call would exceed a limit you can wait or fail.

A short **queue** turns a burst into a small delay. Token bucket limits refill continuously, so a few seconds often helps. But if arrivals stay above capacity, the queue grows for as long as they do. A mechanic gets an answer after the bike has left.

So give the queue a maximum wait. Past it, say "busy, try again" at once. When the provider returns 429 with a `retry-after` header, wait at least that long.

[[exercise: design-rollout]]

## Where it breaks

- **Sizing on averages.** A dashboard showing 30% of the limit per hour can hide minutes at 150%.
- **One question is not one call.** Tool loops, retries and reranking multiply it, and each later call often carries a longer history.
- **A silent cache miss.** A timestamp or user name at the top of the prompt changes the prefix, and everything after it is billed and counted in full.
- **Ramping up.** Some providers also limit how fast usage may grow, so a big launch can get 429s while under the per minute limits.
- **One shared limit.** All 40 shops draw on the same quota. One shop running a bulk job can starve the rest unless you cap each shop.
- **A monthly cap.** A spend limit can stop all requests until the next month. Waiting and retrying will not help.
