# Review the invoice agent

`agent.py` reads a supplier invoice, asks a model what is in it, then acts: fetches the supplier's purchase order, downloads a status page and pays. Anyone who can email Spoke an invoice controls the text in it.

[[scene: brief-agent]]

Read it without running it. There are **five security flaws**. Record each in `answer.toml`:

```toml
[[finding]]
file = "agent.py"
line = 12
why = "What an attacker can do because of this line."
```

If a flaw is a missing check, report the line that performs the action the check should have protected. If it is a bad check or a bad source of trust, report that line. Style problems do not count.
