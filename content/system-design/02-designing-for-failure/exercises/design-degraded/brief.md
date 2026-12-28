# Design booking for a bad model day

Spoke's booking site has a chat assistant. A customer types "my chain skips, can I come Saturday?" and the assistant asks questions, finds a free slot and books it.

[[scene: bad-day]]

Write `design.md`: how booking behaves when the model is **slow**, **wrong** or **down**. There is no single right answer.

**Success looks like** a page where someone can find, for each bad case, what the customer sees and what your system does. Write at least 250 words in total. The file has six headings to fill in; a few sentences under each gets you there.

The level of detail to aim for, on a different problem: "If the card reader gives no answer in 30 seconds, the till offers cash. We never charge twice, because each sale has a number the bank checks."

The facts:

- 40 shops, one web app with 20 workers, one booking database. Peak is 1 chat message a second.
- A model reply normally takes 2 seconds. Last week it took 40 for an hour.
- Customers leave after about 10 seconds with no sign of life.
- The model can call `find_slots(shop, date)` and `create_booking(shop, slot, customer)`.
- It has, once, offered a slot on a Sunday, when every shop is closed.

Say what the customer sees in each case, give real numbers for deadlines and limits, and say how you would notice and recover.

**Grading.** The grading points (the check's criteria) appear only after you write `design.md` and run the check. Grade yourself honestly in `grades.toml`. `met`: the design answers the point with numbers or a named mechanism. `partial`: it mentions the point but leaves out the detail. `missed`: it is absent. Every point needs one of the three. Once all are graded the check passes, so an honest `missed` is allowed.
