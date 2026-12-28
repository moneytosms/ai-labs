# Review the invoice agent

`agent.py` reads a supplier invoice, asks a model what is in it, then acts: fetches the supplier's purchase order, downloads a status page and pays. Anyone who can email Spoke an invoice controls the text in it.

[[scene: brief-agent]]

You are not asked to fix or run anything. You read, and you point at lines.

## One finding, worked through

Here is a different, tiny program:

```python
12  answer = ask_model(email_text)
13  if "DELETE" in answer:
14      delete_all_bookings()
```

Line 14 cannot be undone, and only the model's text decides it. The email steers the model, so a stranger can wipe the bookings. The finding names line 14 and says who can do what.

Now ask three things of `agent.py`, line by line: who chose this value? Who decides this happens? What could leave from here?

There are **five security flaws**. Record each in `answer.toml`:

```toml
[[finding]]
file = "agent.py"
line = 12
why = "What an attacker can do because of this line."
```

If a flaw is a missing check, report the line that performs the action the check should have protected. If it is a bad check or a bad source of trust, report that line. Style problems do not count.

**Success:** the check says 5 of 5 flaws found, with at most 2 findings that match nothing.
