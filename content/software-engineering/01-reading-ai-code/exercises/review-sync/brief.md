An agent wrote Spoke's parts-order sync. It reads well and its tests pass. Shops say that
orders go missing, mostly after a Sunday.

[[scene: sync-map]]

Review `sync_orders.py` without running it. `supplier_api.md` is the supplier's own
documentation: check the code against it, not against what the code seems to assume.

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
