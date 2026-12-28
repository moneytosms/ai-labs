# The chunker that loses the torque value

Search misses values that are in the manuals, and some citations point at the wrong page. Fix `rag.py`.

`chunk_words(text, size, overlap)` splits text into chunks of words, with `0 <= overlap < size`:

- Each chunk has `size` words, except the last, which may be shorter.
- Each chunk starts with the last `overlap` words of the one before it.
- Every word of the text is in some chunk, in order.
- No chunk consists only of words the previous chunk already had.
- Empty text gives `[]`.

[[scene: windows]]

`build_prompt(question, chunks, scores, k=3)` gets chunks as `{"id": ..., "text": ...}` and one score per chunk, in the same order. The prompt holds the `k` highest scoring chunks, best first, one per line as `[id] text`, each id with its own text. The instructions and the question around them are already right.
