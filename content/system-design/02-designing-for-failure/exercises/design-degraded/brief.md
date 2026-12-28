# Design booking for a bad model day

Spoke's booking site has a chat assistant. A customer types "my chain skips, can I come Saturday?" and the assistant asks questions, finds a free slot and books it.

[[scene: bad-day]]

Write `design.md`: how booking behaves when the model is **slow**, **wrong** or **down**.

The facts:

- 40 shops, one web app with 20 workers, one booking database. Peak is 1 chat message a second.
- A model reply normally takes 2 seconds. Last week it took 40 for an hour.
- Customers leave after about 10 seconds with no sign of life.
- The model can call `find_slots(shop, date)` and `create_booking(shop, slot, customer)`.
- It has, once, offered a slot on a Sunday, when every shop is closed.

Say what the customer sees in each case, give real numbers for deadlines and limits, and say how you would notice and recover. When your design is long enough, grade it in `grades.toml` against the criteria the check shows.
