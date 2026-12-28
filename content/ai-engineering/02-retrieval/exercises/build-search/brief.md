# Search the manuals and score the search

Mechanics get torque values from the wrong bike. Before any model is involved, build a search that finds the right chunk and a number that says how often it does. Work in `search.py`. A chunk is `{"id": ..., "text": ...}`, and `manuals.py` has some to try. Use the given `tokenize`.

[[scene: search]]

`search(chunks, query, k=3)` returns up to `k` chunk ids, best first:

- Score by terms, with BM25 or TF-IDF, written by hand.
- A rare query word counts for more than a common one.
- A long chunk must not win just for being long: take chunk length into account.
- A chunk sharing no word with the query is never returned. If none shares a word, return `[]`.

`recall_at_k(chunks, cases, k)` takes cases like `{"question": ..., "relevant": [ids]}`. For each case, find the share of its relevant ids that `search` returns in the top `k`. Return the mean over cases.

When the tests pass, `lab run` prints recall on the sample questions, then answers a question from the manuals using your real endpoint.
