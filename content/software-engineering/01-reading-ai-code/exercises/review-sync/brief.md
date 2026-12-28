An agent wrote Spoke's parts-order sync. It reads well and its tests pass. Shops say that
orders go missing, mostly after a Sunday.

[[scene: sync-map]]

Review `sync_orders.py` without running it. `supplier_api.md` is the supplier's own
documentation: check the code against it, not against what the code seems to assume.

**Reading the database lines.** The text inside `db.execute(...)` is SQL.
`SELECT` looks rows up, `INSERT` adds one, `UPDATE` changes one, and `commit()` saves. Each `?`
is filled with a value from the list that follows.

**Where to start.** Read `run` first, the function cron calls. Then read each function it calls,
one at a time.

**A worked example** on other code:

```python
def total(client):
    return client.get("/total").json()["cents"]
```

Finding: "If the server answers 500, this reads the error body as if it were a total. It needs
`raise_for_status()`."

Facts about the database:

- `shops(id, code)` and `sync_state(key, value)`, where `key` is unique.
- `orders(id, ref, shop_id, status, total_cents, late)`. There is **no** unique index on `ref`.

There are five planted flaws. For each, record a finding in `answer.toml` in your workspace:

```toml
[[finding]]
file = "sync_orders.py"
line = 12
why = "What goes wrong, and with which input or timing."
```

Ask five questions of each step:

- **Input:** what data can arrive, and does the code handle what the supplier's docs promise?
- **Failure:** what if this step raises halfway through?
- **Time:** when is each value read, and which clock or timezone does it use?
- **Concurrency:** what if two runs, or a webhook, touch the same row at once?
- **Trust:** does the code believe something the supplier never promised?

A finding matches a planted flaw when its file is the one named, its line is inside the flaw, and
its `why` is a full sentence. Up to two findings may match nothing.

Run `lab check software-engineering/01-reading-ai-code/review-sync` to see how many you have
found. You are done when it says **5 of 5 flaws found**. Finding two or three first is normal:
check, read what you found, then look again.
