# Better search: rare words and short chunks

Your warm-up counted shared words. `search.py` does exactly that, and everything around it is written: reading the chunks, sorting by score, dropping zeros. You rewrite one function, `score`.

Press Check first. Three tests pass and two fail:

- **A rare word should count for more.** "derailleur" in one chunk says more than "bolt" in most of them.
- **A long chunk should not win for being long.** The same match in a short chunk says more.

Use the BM25 formula from the lesson (the worked example there is a good place to start). `score` gets:

| Name | What it is |
|---|---|
| `query_words` | the question's different words |
| `chunk_words` | this chunk's words, repeats included |
| `all_chunks` | the word list of every chunk |

Add up one value per query word that is in the chunk. `math.log` is the `ln` in the formula. The formula also needs the average number of words per chunk: work it out from `all_chunks`, not from `chunk_words`.

`recall_at_k` here takes `(chunks, cases, k)`, not `(cases, k)` as in build-recall, because it runs your `search` on each case.

**Success:** Check shows `5 passed`. Then `lab run build-search` prints your recall on sample questions and answers one using your real model.
