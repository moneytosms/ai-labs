# Review an AI-written booking agent

A colleague asked a model for "an agent that checks stock and books repairs". It demoed well. It goes live on Monday, takes payment through the booking service, and one server process handles every customer.

[[scene: the-setup]]

A review is reading code and writing down what would go wrong. Read `booking_agent.py`. Do not run it. `TOOLS` (the schemas sent to the model) and `SYSTEM` live elsewhere and are not under review. `customer_id` comes from the logged-in session. The booking service accepts an `Idempotency-Key` header, an extra labelled line sent with each request, like a ticket number written on the envelope.

The file is `booking_agent.py`. It has five parts, in order: calling the model, three tools, a function that picks the tool, and `handle`, the loop you just wrote, which is last.

One worked example, from a different file:

```python
1  def refund(args):
2      api.post("/refunds", json={"amount": args["amount"]})
```

A good finding: line 2, "the model chooses the refund amount, so anyone can talk it into a large one".

There are **5 real flaws**. A line is a flaw if it can cost the shop money, show one customer another's data, or tell a customer something false. Style is not a flaw.

Line numbers: run `cat -n booking_agent.py`, or read the gutter in your editor.

Record each in `answer.toml`:

```toml
[[finding]]
file = "booking_agent.py"
line = 12
why = "What goes wrong, for whom."
```

**Done** when the check says 5 of 5 flaws found. Two findings that match nothing are allowed, so guess when unsure.
