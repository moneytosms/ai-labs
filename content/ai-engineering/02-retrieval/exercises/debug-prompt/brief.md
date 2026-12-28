# The citation that points at the wrong page

A mechanic opened the page the assistant cited, and it was about something else. Fix `build_prompt` in `prompt.py`.

It gets the chunks (`{"id": ..., "text": ...}`) and one score for each, in the same order. It should put the `k` highest scoring chunks in the prompt, best first, one per line:

```
[e3/cockpit] Faceplate bolts 5 Nm.
```

Each id must stand beside **its own** text. The instructions and the question are already right.

**Where to look:** print the result for three chunks whose scores are not in order, and read each line.

**Success:** Check shows `2 passed`.
