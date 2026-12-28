# Measure the desk before you automate it

`tickets.csv` is two shops' front desk export. Before anyone talks about models you need: how many tickets and minutes each category costs, how far a plain keyword rule gets, and which category is most worth automating.

Implement the functions in `baseline.py`. Each takes plain data and returns plain data.

[[scene: brief-numbers]]

## Cleaning rules

The columns are `id, created, category, message, minutes`.

1. **Duplicates.** Rows with the same `id` are one ticket. The row that appears **last** in the file wins (later rows are corrections).
2. **Category labels** (`normalise_label`). Ignore surrounding spaces and letter case. Treat `-` and `_` as spaces, and runs of spaces as one. Then look the result up in `ALIASES`. Anything not in it, including an empty label, is `"unlabelled"`.
3. **Dates** (`parse_date`). Two formats occur: `2026-03-09` and `09/03/2026` (day first). Surrounding spaces are ignored. A blank date gives `None`. Anything else raises `ValueError`.
4. **Minutes.** A value that is blank, not a number, or zero or less is *missing*. Missing is not zero: fill it with the median of the known minutes in the same category. If that category has none, use the median of all known minutes. If there are rows but none has known minutes, raise `ValueError` rather than invent a number. No rows at all gives an empty list. Do this after removing duplicates.

`clean` returns one `Ticket` per id.

## Numbers

- `totals(tickets)`: `{category: (ticket_count, total_minutes)}`.
- `classify(message)`: a category matches if any of its `KEYWORDS` appears in the message as a **whole word or phrase**, ignoring case. Return the category if exactly one matches. Return `None` if none or several do.
- `score(tickets)`: `(coverage, accuracy)`. Coverage is the share of all tickets where `classify` returns a category. Accuracy is the share of correct answers among tickets that got a category **and** are not `"unlabelled"` (you cannot mark an answer without a label). If there is nothing to divide by, the value is `0.0`.
- `best_target(tickets)`: the category with the most total minutes, never `"unlabelled"` and never `"complaint"` (Spoke always sends complaints to a person). On a tie, the alphabetically first.

## When it passes

Run `python -c "import baseline, csv; t = baseline.clean(csv.DictReader(open('tickets.csv'))); print(baseline.totals(t), baseline.score(t), baseline.best_target(t))"` and read the numbers. Is the most common category the one you would pick?

`main.py` is optional. It asks a real model to label the same tickets so you can compare it with your keyword rule: `lab run build-baseline`.
