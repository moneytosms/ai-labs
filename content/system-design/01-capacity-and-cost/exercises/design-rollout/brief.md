# Design the 40-shop rollout

Write `design.md`: how Spoke's assistant runs in 40 shops. There is no single right answer. You already did the hard sums in the earlier steps; now say what you would build.

**Success looks like** a page that a colleague could build from: numbers where you can, a sentence on why, and an honest "I am assuming" where the brief is silent. Write at least 250 words in total. The file has six headings to fill in; a few sentences under each gets you there.

The level of detail to aim for, on a different problem: "I assume 50 orders a day, mostly at lunch, so about 1 a minute at the busiest. One server is plenty. The first thing to run out would be the card reader, so I would add a second."

## The one-page brief

[[scene: rollout]]

- 40 shops, each with 3 mechanics and 2 front desk staff. Shops open 08:00 to 18:00, six days a week. Saturday morning and Monday morning are the busiest.
- Mechanics ask about torque specs and repair steps: about 25 questions each a day. Front desk asks about bookings and parts: about 40 each a day.
- One shop has run it for a month: a question takes 2.5 model calls on average, a call sends about 6,000 input tokens (4,500 of them a stable prefix: the same opening text at the start of every call. The provider can cache it, so re-reading it costs less) and returns 400. A call takes 5 seconds, 15 at the slow end.
- Sources: 2,000 pages of repair manuals, shared by all shops. Each shop's bookings, customers and price list, which only that shop may see.
- Model account limits: 100 requests, 200,000 uncached input tokens and 30,000 output tokens per minute. Cache reads do not count.
- Prices per million tokens: $3 input, $0.30 cached input, $15 output.
- Budget: $8,000 a month. A mechanic with greasy hands will not wait more than 20 seconds.

**Grading.** The grading points (the check's criteria) appear only after you write `design.md` and run the check. Grade yourself honestly in `grades.toml`. `met`: the design answers the point with numbers or a named mechanism. `partial`: it mentions the point but leaves out the detail. `missed`: it is absent. Every point needs one of the three. Once all are graded the check passes, so an honest `missed` is allowed.
