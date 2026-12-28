# Capacity and cost: estimate before you build

Spoke's assistant works in one shop. On Monday it goes live in 40. Will it hold, and what will the bill be?

Arithmetic can answer this before Monday. It only has to tell "fine" from "off by ten".

## From habits to requests

Start with people, not servers. Write down every number, even the guesses.

[[scene: habits]]

Over a 10 hour day, 12,000 calls is 0.33 a second. Nobody arrives that evenly.

[[scene: peak]]

## Calls in progress

In a stable system, **Little's law** says:

```
in flight = arrival rate x time each one spends inside
```

[[scene: in-flight]]

## Tokens and limits

Providers limit requests and tokens per minute, often input and output separately. Cross any one and you get HTTP 429.

Say each call sends 5,000 input tokens, 4,000 of them a **cached** prefix, and gets 500 back. Your account allows 80 requests, 100,000 input and 20,000 output tokens a minute. Cache reads do not count against input, as on most Claude models. Check your own provider.

<details class="predict"><summary>Predict: at 60 calls a minute, which limit is hit?</summary>

Output, although it is the smallest token count. Compare each use with its own limit, not the token counts with each other.

</details>

[[scene: limits]]

## Money

Round prices per million tokens: $3 input, $0.30 cached input, $15 output.

[[scene: bill]]

At 26 working days, 312,000 calls cost about $3,650 a month. Cache writes can cost extra; this leaves them out.

[[exercise: build-estimator]]

## Which assumption matters

Do not polish every guess. Double or halve each one and see which moves the answer across a line.

| Guess | What it moves |
|---|---|
| Peak factor | Limits, not the bill |
| Questions per user | Both, in proportion |
| Output length | Most of the bill, the tightest limit |
| Cache hit rate | A cliff |

[[scene: cache-cliff]]

One week of logs from the first shop gives you tokens, calls per question and hit rate. Measure what could flip your decision.

## Queue or reject

A short **queue** turns a burst into a small delay. It cannot create capacity.

[[scene: queue]]

When a 429 carries a `retry-after` header, wait at least that long.

[[exercise: design-rollout]]

## Where it breaks

- **Sizing on averages.** An hourly chart at 30% of the limit can hide minutes at 150%.
- **One question is not one call.** Tool loops, retries and reranking multiply it.
- **A silent cache miss.** A timestamp at the top of the prompt changes the prefix, so everything after it is billed and counted in full.
- **Ramping up.** Some providers limit how fast usage may grow, so a launch can get 429s under the per minute limits.
- **One shared limit.** A shop running a bulk job can starve the other 39 unless each shop has a cap.
- **A monthly cap.** A spend limit can stop all requests until next month. Waiting will not help.
