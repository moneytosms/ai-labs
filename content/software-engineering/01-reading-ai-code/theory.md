# Reading AI code

An AI wrote the program that copies Spoke's parts orders from the supplier. It looked tidy and
its tests passed. Weeks later a mechanic is waiting for brake pads that were shipped against
an order Spoke never recorded.

Tidy code is what a model produces most easily, so tidiness tells you little. Bugs live in
what the code assumes: that things work, stay still and arrive as expected.

To **review** code is to question those assumptions, one at a time.

## Start with failure

Python reports a failure by raising an **exception**. `try` and `except` catch it so the
program can carry on. Carrying on is where trouble starts.

<details class="predict"><summary>Predict: a nightly job saves each row of a stock file inside try/except, then marks the file as imported. What happens to a row that fails?</summary>

It is gone. The file is marked done, so nothing reads that row again. The only trace is a
message nobody reads.

</details>

[[scene: swept-under]]

So follow every `except` and ask: what does the program claim afterwards? Is it still true?

[[exercise: first-fix]]

One failure raises nothing at all. When a service answers 503, `httpx` hands you that answer
like any other, until you call `raise_for_status()`.

## Then: who else holds this?

A **cache** saves an answer so it need not be fetched again. Each saved answer has a label,
its **key**, and a lifetime, after which it is fetched afresh.

A Python dict you return is not a copy. The caller gets the very same object.

[[scene: shared-quote]]

`copy.deepcopy(price)` makes a separate copy, including the lists and dicts inside it.

So ask of a cache: what is in the key, what gets saved, who can change it, when does it expire?

[[exercise: debug-cache]]

## Time: whose clock?

UTC is the world's reference time. A Python time that carries its zone is called *aware*.
One without a zone is *naive*: digits with no place attached.

[[scene: lost-zone]]

Check units too. Seconds and milliseconds look the same in code.

## Two at once

A **database** keeps tables of rows. You talk to it in SQL: `SELECT` looks rows up, `INSERT`
adds one.

Programs often run twice at the same moment: a timer starts a new run while the last is still
going, or two requests arrive together. Look at this:

```python
if not db.execute("SELECT 1 FROM bookings WHERE slot = ?", (slot,)).fetchone():
    db.execute("INSERT INTO bookings (slot) VALUES (?)", (slot,))
```

It reads "book the slot if it is free".

[[scene: double-booking]]

This is a **race**. The fix is to let the database do both in one step. A *unique index* tells
it never to accept two rows with the same slot.

## Trust: who wrote this value?

The `?` above is a placeholder: the value travels separately from the SQL. Gluing text into
the SQL instead lets whoever wrote that text write part of your command.

[[scene: paste-or-placeholder]]

## Check the other side

A model writes calls from memory. It may expect a service to send everything at once when it
sends one page at a time, or invent a package that does not exist.

[[scene: ghost-package]]

Open the documentation for every call that matters.

## Put it together

Read once to learn what the code means to do. Then follow one record, here one order, from
arrival to storage, asking five questions.

[[scene: five-questions]]

Two words you will meet: a **bookmark** (or cursor) remembers how far a job got, and a
**webhook** is a message the supplier sends when an order changes.

[[exercise: review-sync]]

## Where it breaks

- **Questions find bad assumptions, not wrong rules.** Code can handle every failure and still
  charge the wrong tax.
- **Huge changes defeat review.** Ask for smaller ones.
- **A model reviewing its own code** can repeat its assumptions. Check what it claims.
- **Races rarely show up in testing.** You find them by reading.
- **False alarms cost trust.** Name the input or timing that breaks, and what goes wrong.
