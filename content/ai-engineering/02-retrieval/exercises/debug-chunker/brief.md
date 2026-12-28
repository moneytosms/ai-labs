# The chunker that loses the torque value

Some values are in Spoke's manuals, yet search never finds them: they are not in any chunk. Fix `chunk_words` in `rag.py`.

`chunk_words(text, size, overlap)` cuts a text into pieces of `size` words. Each piece begins with the last `overlap` words of the one before. `overlap` is always smaller than `size`.

[[scene: windows]]

So `chunk_words("a b c d e f g h i", 4, 1)` returns:

```python
["a b c d", "d e f g", "g h i"]
```

- Every word is in some chunk, in order.
- The last chunk may be shorter.
- No chunk holds only words the one before already had.
- An empty text gives `[]`.

**Where to look:** run the example above with the current code and compare.

**Success:** Check shows `63 passed` (many tests are the same rule on different lengths). There are two or three things wrong, all in this one function.
