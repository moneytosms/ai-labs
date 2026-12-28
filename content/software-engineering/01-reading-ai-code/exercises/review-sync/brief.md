An agent wrote Spoke's parts-order sync. It reads well and its tests pass. Shops say that
orders go missing, mostly after a Sunday.

[[scene: sync-map]]

Review `sync_orders.py` without running it. `supplier_api.md` is the supplier's own
documentation: check the code against it, not against what the code seems to assume.

**Reading the database lines.** The text inside `db.execute(...)` is SQL.
`SELECT` looks rows up, `INSERT` adds one, `UPDATE` changes one, and `commit()` saves. Each `?`
is filled with a value from the list that follows.

**Where to start.** Read `run` at the bottom first. It calls everything else. Then read each
function it calls, one at a time.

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

There are five planted flaws. For each, record a finding in `answer.toml` (or mark the line in
the browser):

```toml
[[finding]]
file = "sync_orders.py"
line = 12
why = "What goes wrong, and with which input or timing."
```

Walk the five questions from the lesson: input, failure, time, concurrency, trust. You pass
when every planted flaw has a finding on one of its lines with a reason. At most two findings
may match nothing.

You are done when the check says **5 of 5 flaws found**. Finding two or three first is normal:
check, read what you found, then look again.
