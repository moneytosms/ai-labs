# Rollout design

## Estimates

Per shop a day: 3 mechanics x 25 + 2 desk x 40 = 155 questions. 40 shops: 6,200 questions, x 2.5 = 15,500 calls. Over 10 hours that averages 0.43 calls a second. I assume Saturday and Monday mornings run at 3x, so the peak is 1.3 a second, or 78 a minute.

- In flight: 1.3 x 5 s = 6.5, and about 20 if calls slow to 15 s.
- Uncached input: 78 x 1,500 = 117,000 a minute of 200,000 (59%).
- Output: 78 x 400 = 31,200 a minute of 30,000 (104%).
- Requests: 78 of 100 (78%).
- Cost per call: 1,500 x $3 + 4,500 x $0.30 + 400 x $15, per million = $0.0119. 26 days x 15,500 = 403,000 calls, about $4,800.

## Bottleneck

Output tokens, full at 75 calls a minute. We cross it in the busiest minutes. Fixes in order: ask for short answers (300 output tokens brings the peak to 78%), then request a higher limit before launch. Calls that would exceed the limit wait in a queue for at most 5 s, then the user sees "busy, try again". On a 429 we wait for retry-after inside that budget. We roll out 5, then 15, then 40 shops, which also avoids a sudden ramp.

## Data flow and storage

Browser to our API, which reads the session, searches the manual index, reads bookings through tools and calls the model. The prompt is instructions and tool definitions first (stable, cached), then retrieved pages, then the question. Manuals are one shared read-only index. Bookings, customers and prices stay in the booking database. We log token counts and latency per call, without customer text.

## Tenant separation

The shop id comes from the signed-in session. Tools add it to every query in code; the model cannot pass one. Any answer cache is keyed by shop. Each shop is capped at 10 calls a minute so a bulk task cannot starve the others.

## Cost control

Maximum output length, at most 6 calls per question, a daily spend alert at $250 and a hard monthly cap at $8,000. A test fails the build if anything variable appears before the cached prefix.

## Measured

Per shop: calls per question, input, cached and output tokens, latency at the 50th and 95th percentile, 429s, cost. The assumption to check first is the peak factor: at 2x we fit today's limits, at 4x we need a much higher one. The second is the cache hit rate: if it drops to zero, uncached input reaches 468,000 a minute, more than twice the limit.
