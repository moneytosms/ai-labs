# Supplier orders API

`GET /orders?updated_after=<timestamp>&limit=<n>`

- Returns `{"orders": [...], "next_page": "<token>" | null}`.
- Orders are sorted by `updated_at`, oldest first.
- `updated_after` is exclusive: only orders with a later `updated_at` are returned.
- At most `limit` orders per response. To get the rest, send the same request again
  with `page=<next_page>`.
- Timestamps are ISO 8601 with an offset, for example `2026-03-01T23:00:00+00:00`.
  They have one-second precision.
- Every Sunday night a batch job reprices open orders. All orders it touches get the
  same `updated_at`.

An order:

```json
{"ref": "PO-1042", "shop_code": "LDS-03", "status": "open", "total_cents": 4599,
 "ship_by": "2026-03-04T17:00:00+00:00", "updated_at": "2026-03-01T23:00:00+00:00"}
```
