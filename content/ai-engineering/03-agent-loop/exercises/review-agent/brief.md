# Review an AI-written booking agent

A colleague asked a model for "an agent that checks stock and books repairs". It demoed well. It goes live on Monday, takes payment through the booking service, and one server process handles every customer.

[[scene: the-setup]]

Read `booking_agent.py`. Do not run it. `TOOLS` (the schemas sent to the model) and `SYSTEM` live elsewhere and are not under review. `customer_id` comes from the logged-in session. The booking service accepts an `Idempotency-Key` header.

There are **5 real flaws**. Each can cost money, expose a customer or mislead one. Style is not a flaw.

Record each in `answer.toml`:

```toml
[[finding]]
file = "booking_agent.py"
line = 12
why = "What goes wrong, for whom."
```
