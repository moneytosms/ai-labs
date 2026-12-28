# Clean the export

`tickets.csv` is a front desk export: one line per customer contact. It is messy. Your job is to turn it into a tidy list, following four rules.

[[scene: brief-clean]]

Work top to bottom in `clean.py`. A `Ticket` is a small record: build one with `Ticket(id, created, category, message, minutes)` and read it back with `t.category`.

## The rules

1. **Duplicates.** Lines with the same `id` are one ticket. The line that appears **last** wins (later lines are corrections).
2. **Category labels** (`normalise_label`). Ignore outer spaces and letter case. Treat `-` and `_` as spaces, and several spaces as one. Then look the result up in `ALIASES`. Anything not there, including an empty label, is `"unlabelled"`.
3. **Dates** (`parse_date`). Two formats occur: `2026-03-09` and `09/03/2026` (day first). Ignore outer spaces. A blank gives `None`. Anything else raises `ValueError`.
4. **Minutes.** Blank, not a number, or zero or less means *missing*. Missing is not zero: use the **median** (the middle value once sorted) of the known minutes in the same category. If that category has none, use the median of all known minutes. If there are rows but none has known minutes, raise `ValueError`. No rows gives an empty list. Remove duplicates first, so a replaced line's old minutes never count toward a median.

## Small examples of the tools

```python
{"T1": "old", "T2": "x"} | {"T1": "new"}  # a dict keeps one value per key
" ".join("repair   status".split())  # "repair status"
datetime.strptime("09/03/2026", "%d/%m/%Y").date()
median([4, 30, 5])  # 5
float("n/a")  # raises ValueError
```

**Success:** all tests pass, and your list has 59 tickets.
