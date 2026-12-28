# Reading AI code

An agent wrote the job that pulls Spoke's parts orders from the supplier. Small functions,
type hints, docstrings, logging, green tests. It was merged the same day. Now a shop is
waiting on brake pads that the supplier shipped against an order Spoke never recorded.

Nothing in the style warned anyone. Clean style is what a model produces most reliably, so it
tells you almost nothing. The bugs live in what the code assumes about the world.

<details class="predict"><summary>Predict: the sync saves each order inside try/except, logs failures, then stores the newest timestamp it saw. What happens to an order that fails?</summary>

It is gone. The next run asks only for orders after the stored timestamp, so the failed one is
never requested again. The job reports success. The only trace is a warning in a log that
nobody reads on Sunday.

</details>

## Five questions

Read the code once for what it means to do. Then go over it five more times, asking one
question each time.

![Data flows from the supplier through parsing to the database; errors and the cursor are followed separately](assets/follow-the-data.svg)

**Input. What does it assume arrives?** Find every value that comes from outside: HTTP bodies,
query strings, files, model output. What if it is missing, empty, huge, or contains a quote?

**Failure. What happens when a step does not work?** Follow each `except` to where control
goes next. Then look for steps that fail without raising. `httpx` returns a 503 as an
ordinary response. It raises for the status only if you call `raise_for_status()`.

**Time. Which clock, which zone, which unit?** Python has naive datetimes (no zone) and aware
ones. `replace(tzinfo=None)` does not convert to local time. It deletes the zone and keeps the
digits. Look for seconds mixed with milliseconds, and for timestamps used as if unique.

**Concurrency. Who else is running this?** Slow cron jobs overlap themselves. Web servers run
requests in parallel. For every "look, then act" pair, ask what happens if another caller acts
in between.

```python
if not db.execute("SELECT 1 FROM bookings WHERE slot = ?", (slot,)).fetchone():
    db.execute("INSERT INTO bookings (slot) VALUES (?)", (slot,))  # two callers get here
```

A unique index plus `ON CONFLICT` moves the check into the database, where it is atomic.

**Trust. Who can influence this value?** Data from a supplier is not yours. If it is pasted
into SQL text, a shell command or a file path, its author is now writing your program.
Placeholders (`?`) send the value separately from the statement.

## Follow the data, then the errors

Pick one record and trace it from where it enters to where it is stored. Write down each place
it can be dropped, duplicated or changed. Then do the same for one exception: where is it
raised, who catches it, and what state has already moved? Anything that marks progress (a
cursor, an offset, a "done" flag) must move only after the work it stands for has succeeded.

## Check the other side

Generated code calls APIs from memory. Sometimes the method, parameter or package does not
exist. A study of code-generating models found them recommending packages that were never
published, which an attacker can then register. More often the API exists and behaves
differently from what the code assumes: a page limit, an exclusive filter, a token you were
meant to follow. Open the documentation for every call that matters. "The tests pass" does not
help when the fake in the test was written from the same wrong assumption.

Now use all of it on the sync.

[[exercise: review-sync]]

## Shared state

<details class="predict"><summary>Predict: a cache stores a dict and returns it. One caller applies a discount by editing that dict. What does the next caller see?</summary>

The discounted price. Both hold the same object, so there is no "their copy". The bug shows up
far from its cause, and only for whoever asks second.

</details>

Caches deserve suspicion because one wrong entry is repeated to everyone until it expires. Ask
what is in the key, what gets stored, who can modify it, and when it dies.

[[exercise: debug-cache]]

## Where it breaks

- **The questions find assumptions, not wrong requirements.** Code can handle every failure and
  still charge the wrong tax. Someone has to know what it was meant to do.
- **Large diffs defeat review.** Attention runs out. Ask for smaller changes rather than
  skimming big ones.
- **Asking the author model to review itself** can repeat its own assumptions. It can help you
  search, but verify each claim against the code and the docs.
- **Races rarely reproduce.** Passing a hundred times proves little. You find them by reading.
- **False alarms cost trust.** A finding should name the input or timing that breaks and what
  goes wrong. If you cannot, it is a question, not a finding.
