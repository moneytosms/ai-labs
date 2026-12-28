# Reading AI code

An agent wrote the job that pulls Spoke's parts orders. Small functions, type hints, green
tests. Merged the same day. Now a mechanic is waiting on brake pads that the supplier shipped
against an order Spoke never recorded.

Clean style is what a model produces most reliably, so it tells you almost nothing. The bugs
live in what the code assumes about the world.

## Five questions

Read once for what the code means to do. Then go over it five more times.

[[scene: five-questions]]

## Failure: where does control go?

<details class="predict"><summary>Predict: a stock import saves each row inside try/except, logs failures, then marks the file as imported. What happens to a row that fails?</summary>

It is gone. The file is marked done, so nothing reads that row again, and the job reports
success. The only trace is a warning that nobody reads on Sunday.

</details>

[[scene: swept-under]]

Follow each `except` to what happens next. A cursor, offset or "done" flag must move only
after the work it stands for has succeeded.

Some failures never raise. `httpx` returns a 503 as an ordinary response until you call
`raise_for_status()`.

## Time: which clock, which unit?

Python has naive datetimes (no zone) and aware ones.

[[scene: lost-zone]]

Look also for seconds mixed with milliseconds, and timestamps used as if they were unique.

## Concurrency: who else is running this?

Slow cron jobs overlap themselves. Web servers run requests in parallel. For every "look,
then act" pair, ask what happens if someone acts in between.

```python
if not db.execute("SELECT 1 FROM bookings WHERE slot = ?", (slot,)).fetchone():
    db.execute("INSERT INTO bookings (slot) VALUES (?)", (slot,))  # two callers get here
```

[[scene: double-booking]]

A unique index plus `ON CONFLICT` moves the check into the database, where it is atomic.

## Trust: who can write this value?

Supplier data is not yours.

[[scene: paste-or-placeholder]]

The same goes for shell commands and file paths.

## Check the other side

Generated code calls APIs from memory. A study of code-generating models found them
recommending packages that were never published.

[[scene: ghost-package]]

More often the API exists and behaves differently: a page limit, an exclusive filter, a token
you were meant to follow. Read the docs for every call that matters. A fake written from the
same wrong assumption will pass.

## Your turn

Trace one record from where it enters to where it is stored. Note every place it can be
dropped, duplicated or changed. Then do the same for one exception.

[[exercise: review-sync]]

## Shared state

<details class="predict"><summary>Predict: a cache stores a dict and returns it. One caller applies a discount by editing that dict. What does the next caller see?</summary>

The discounted price. Both hold the same object, so there is no "their copy".

</details>

[[scene: shared-quote]]

One wrong cache entry is repeated to everyone until it expires. Ask what is in the key, what
gets stored, who can change it, and when it dies.

[[exercise: debug-cache]]

## Where it breaks

- **The questions find assumptions, not wrong requirements.** Code can handle every failure
  and still charge the wrong tax.
- **Large diffs defeat review.** Ask for smaller changes rather than skimming big ones.
- **Asking the author model to review itself** can repeat its assumptions. Verify each claim
  against the code and the docs.
- **Races rarely reproduce.** Passing a hundred times proves little. You find them by reading.
- **False alarms cost trust.** A finding names the input or timing that breaks and what goes
  wrong. Otherwise it is a question.
