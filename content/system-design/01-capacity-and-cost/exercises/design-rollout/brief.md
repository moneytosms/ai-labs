# Design the 40-shop rollout

Write `design.md`: how Spoke's assistant runs in 40 shops. One or two pages. Numbers, not adjectives. Where a number is missing, assume one and say so.

## The one-page brief

[[scene: rollout]]

- 40 shops, each with 3 mechanics and 2 front desk staff. Shops open 08:00 to 18:00, six days a week. Saturday morning and Monday morning are the busiest.
- Mechanics ask about torque specs and repair steps: about 25 questions each a day. Front desk asks about bookings and parts: about 40 each a day.
- One shop has run it for a month: a question takes 2.5 model calls on average, a call sends about 6,000 input tokens (4,500 of them a stable prefix that caches) and returns 400. A call takes 5 seconds, 15 at the slow end.
- Sources: 2,000 pages of repair manuals, shared by all shops. Each shop's bookings, customers and price list, which only that shop may see.
- Model account limits: 100 requests, 200,000 uncached input tokens and 30,000 output tokens per minute. Cache reads do not count.
- Prices per million tokens: $3 input, $0.30 cached input, $15 output.
- Budget: $8,000 a month. A mechanic with greasy hands will not wait more than 20 seconds.

When your design is long enough, grade it in `grades.toml` against the criteria the check shows.
